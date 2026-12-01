from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from app.models.user_models import User, plan_value
from app.models.monetization_models import CreditLedger, CreditUsage, PlanCatalog
from app.services import operational_monitoring as ops
import json
import hashlib
import uuid


OPERATION_COSTS = {
    "ai_consultation": 2,
    "plan_generation": 8,
    "plan_revision": 3,
    "design_improvement": 2,
    "plan_repair": 4,
    "boq_calculation": 0,
    "pdf_dxf_export": 0,
    "client_3d_view": 0,
    "geometry_validation": 0,
    "project_crud": 0,
    "supplier_browse": 0,
}


CLOSED_TESTING_ALLOCATION_CREDITS = 24
CLOSED_TESTING_ALLOCATION_REF_PREFIX = "closed_testing_alloc_v1"


class CreditService:
    @staticmethod
    def get_operation_cost(operation_type: str) -> int:
        return OPERATION_COSTS.get(operation_type, 8)  # default to 8 for plan generation

    @staticmethod
    def get_available_credits(user: User, db: Session) -> int:
        return user.credits or 0

    @staticmethod
    def ensure_closed_testing_allocation(user: User, db: Session) -> bool:
        """Grant the owner-approved one-time 24-credit closed-testing allocation.

        Idempotent via deterministic ledger ref. Does not modify existing balances
        when allocation already exists. Preserves historical/paid balances.
        """
        from app.config import settings
        if settings.SUBSCRIPTIONS_ENABLED:
            return False
        ref = f"{CLOSED_TESTING_ALLOCATION_REF_PREFIX}_{user.id}"
        existing = db.query(CreditLedger).filter_by(idempotency_ref=ref).first()
        if existing:
            return False

        locked_user = db.query(User).filter_by(id=user.id).with_for_update().first()
        if not locked_user:
            return False
        existing = db.query(CreditLedger).filter_by(idempotency_ref=ref).first()
        if existing:
            return False

        has_any_ledger = db.query(CreditLedger.id).filter(CreditLedger.user_id == locked_user.id).first() is not None
        initial_credits = locked_user.credits or 0
        # Preserve pre-existing balances: if account already has credits/history but
        # no closed-testing marker, record marker without adding duplicate credits.
        grant_amount = 0 if has_any_ledger or initial_credits > 0 else CLOSED_TESTING_ALLOCATION_CREDITS

        db.add(CreditLedger(
            user_id=locked_user.id,
            entry_type="grant",
            amount=grant_amount,
            source="closed_testing_allocation",
            idempotency_ref=ref,
            description="One-time closed-testing allocation marker (24 credits, owner-approved M10)"
        ))
        if grant_amount:
            locked_user.credits = initial_credits + grant_amount
        try:
            db.commit()
            db.refresh(locked_user)
            user.credits = locked_user.credits
            return True
        except IntegrityError:
            db.rollback()
            db.refresh(user)
            return False

    @staticmethod
    def reserve_credits(user: User, operation_type: str, idempotency_key: str, db: Session, project_id: int = None, payload: dict = None) -> CreditUsage:
        cost = CreditService.get_operation_cost(operation_type)

        # Deterministic payload normalization and fingerprinting
        canonical_payload = json.dumps(payload or {}, sort_keys=True)
        payload_signature = hashlib.sha256(f"{user.id}:{operation_type}:{cost}:{canonical_payload}".encode()).hexdigest()

        # Check existing idempotency key in usage records
        existing_usage = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
        if existing_usage:
            if existing_usage.user_id != user.id:
                ops.record_credit_reservation_failure("idempotency_mismatch", operation_type)
                raise HTTPException(status_code=400, detail="Idempotency key mismatch for user")
            # Verify payload fingerprint / signature conflict
            if existing_usage.model_metadata and existing_usage.model_metadata != payload_signature:
                ops.record_credit_reservation_failure("payload_conflict", operation_type)
                raise HTTPException(status_code=400, detail="Idempotency key reuse with conflicting payload or parameters")
            if existing_usage.credit_cost != cost or existing_usage.operation_type != operation_type:
                ops.record_credit_reservation_failure("operation_conflict", operation_type)
                raise HTTPException(status_code=400, detail="Idempotency key reuse with conflicting operation or cost")
            ops.record_credit_reservation("idempotent_reuse", operation_type)
            return existing_usage

        # Row-level locking on user row for PostgreSQL concurrency safety (`with_for_update`)
        locked_user = db.query(User).filter_by(id=user.id).with_for_update().first()
        if not locked_user:
            ops.record_credit_reservation_failure("user_not_found", operation_type)
            raise HTTPException(status_code=404, detail="User not found")

        from app.config import settings
        bypass_for_plan = settings.SUBSCRIPTIONS_ENABLED and plan_value(locked_user.plan_type) in ["pro", "enterprise"]
        available = locked_user.credits or 0
        if not bypass_for_plan and available < cost:
            ops.record_credit_reservation_failure("insufficient_credits", operation_type)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient credits. Required: {cost}, Available: {available}. Please purchase more credits or upgrade."
            )

        if cost > 0 and not bypass_for_plan:
            # Atomic balance deduction to prevent concurrent overspend.
            updated = db.query(User).filter(User.id == locked_user.id, (User.credits or 0) >= cost)
            # SQLAlchemy can't compare None>=cost reliably in Python expression; use explicit condition
            from sqlalchemy import and_, or_
            updated = db.query(User).filter(
                User.id == locked_user.id,
                User.credits.isnot(None),
                User.credits >= cost,
            ).update({User.credits: User.credits - cost}, synchronize_session=False)
            if updated != 1:
                db.rollback()
                ops.record_credit_reservation_failure("concurrent_insufficient_credits", operation_type)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient credits. Required: {cost}. Please purchase more credits or upgrade."
                )
            db.refresh(locked_user)

        usage = CreditUsage(
            user_id=locked_user.id,
            operation_type=operation_type,
            credit_cost=cost,
            status="reserved",
            idempotency_key=idempotency_key,
            project_id=project_id,
            model_metadata=payload_signature,
        )
        db.add(usage)

        if cost > 0 and not bypass_for_plan:
            ledger_ref = f"res_{idempotency_key}"
            existing_ledger = db.query(CreditLedger).filter_by(idempotency_ref=ledger_ref).first()
            if not existing_ledger:
                db.add(CreditLedger(
                    user_id=locked_user.id,
                    entry_type="reservation",
                    amount=-cost,
                    source=operation_type,
                    idempotency_ref=ledger_ref,
                    description=f"Reservation for {operation_type}"
                ))

        try:
            db.commit()
            db.refresh(usage)
            ops.record_credit_reservation("reserved", operation_type)
            return usage
        except IntegrityError:
            db.rollback()
            existing_usage = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
            if existing_usage:
                if not existing_usage.model_metadata or existing_usage.model_metadata == payload_signature:
                    ops.record_credit_reservation("idempotent_reuse", operation_type)
                    return existing_usage
                ops.record_credit_reservation_failure("payload_conflict", operation_type)
                raise HTTPException(status_code=400, detail="Idempotency key reuse with conflicting payload or parameters")
            ops.record_credit_reservation_failure("concurrent_conflict", operation_type)
            raise HTTPException(status_code=400, detail="Concurrent idempotency conflict")

    @staticmethod
    def commit_usage(idempotency_key: str, db: Session):
        usage = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
        if usage and usage.status == "reserved":
            usage.status = "completed"
            db.commit()
            db.refresh(usage)
            ops.record_credit_commit(usage.operation_type)
        elif usage:
            ops.record_credit_commit_skipped(f"status_{usage.status}", usage.operation_type)
        else:
            ops.record_credit_inconsistency("commit_missing_usage", "unknown")
        return usage

    @staticmethod
    def release_reservation(idempotency_key: str, reason: str, db: Session):
        usage = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
        if usage and usage.status == "reserved":
            usage.status = "released"
            usage.failure_reason = reason
            cost = usage.credit_cost
            if cost > 0:
                refund_ref = f"rel_{idempotency_key}"
                existing_ledger = db.query(CreditLedger).filter_by(idempotency_ref=refund_ref).first()
                if not existing_ledger:
                    user = db.query(User).filter_by(id=usage.user_id).first()
                    refund_entry = CreditLedger(
                        user_id=usage.user_id,
                        entry_type="refund",
                        amount=cost,
                        source=f"{usage.operation_type}_refund",
                        idempotency_ref=refund_ref,
                        description=f"Refund for failed {usage.operation_type}: {reason}"
                    )
                    db.add(refund_entry)
                    if user:
                        user.credits = (user.credits or 0) + cost
            db.commit()
            ops.record_credit_release(reason, usage.operation_type)
        elif usage:
            ops.record_credit_release_skipped(f"status_{usage.status}", usage.operation_type)
        else:
            ops.record_credit_inconsistency("release_missing_usage", "unknown")

    @staticmethod
    def grant_purchase(user: User, transaction_id_str: str, credits_amount: int, db: Session):
        ledger_ref = f"txn_{transaction_id_str}"
        existing_ledger = db.query(CreditLedger).filter_by(idempotency_ref=ledger_ref).first()
        if existing_ledger:
            return False  # Already granted (idempotent safeguard)

        ledger_entry = CreditLedger(
            user_id=user.id,
            entry_type="purchase",
            amount=credits_amount,
            source="credit_pack_purchase",
            idempotency_ref=ledger_ref,
            description=f"Purchased {credits_amount} credits via transaction {transaction_id_str}"
        )
        db.add(ledger_entry)
        user.credits = (user.credits or 0) + credits_amount
        db.commit()
        db.refresh(user)
        return True

    @staticmethod
    def allocate_monthly_credits(user: User, plan_slug: str, billing_cycle_key: str, db: Session):
        plan = db.query(PlanCatalog).filter_by(slug=plan_slug).first()
        if not plan or plan.credits_monthly <= 0:
            return False

        ledger_ref = f"alloc_{user.id}_{billing_cycle_key}"
        existing_ledger = db.query(CreditLedger).filter_by(idempotency_ref=ledger_ref).first()
        if existing_ledger:
            return False  # Already allocated for this cycle

        ledger_entry = CreditLedger(
            user_id=user.id,
            entry_type="monthly_allocation",
            amount=plan.credits_monthly,
            source=f"subscription_{plan_slug}",
            idempotency_ref=ledger_ref,
            description=f"Monthly credit allocation for {plan_slug} plan (Cycle: {billing_cycle_key})"
        )
        db.add(ledger_entry)
        user.credits = (user.credits or 0) + plan.credits_monthly
        db.commit()
        db.refresh(user)
        return True

    @staticmethod
    def admin_adjustment(user: User, admin_user: User, amount: int, reason: str, ref_id: str, db: Session):
        ledger_ref = f"admin_adj_{ref_id}"
        existing_ledger = db.query(CreditLedger).filter_by(idempotency_ref=ledger_ref).first()
        if existing_ledger:
            raise HTTPException(status_code=400, detail="Idempotency reference already used for admin adjustment")

        new_balance = (user.credits or 0) + amount
        if new_balance < 0:
            raise HTTPException(status_code=400, detail=f"Adjustment would result in negative balance ({new_balance}).")

        ledger_entry = CreditLedger(
            user_id=user.id,
            entry_type="admin_adjustment",
            amount=amount,
            source=f"admin_{admin_user.id}",
            idempotency_ref=ledger_ref,
            description=f"Admin adjustment by admin #{admin_user.id}: {reason}"
        )
        db.add(ledger_entry)
        user.credits = new_balance
        db.commit()
        db.refresh(user)
        return ledger_entry
