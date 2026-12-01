# NAKSHA AI — MASTER DEVELOPMENT & PRODUCTION LAUNCH ROADMAP
## Complete Project-to-Production Plan | Scope-Frozen Baseline

**Project:** Naksha AI  
**Frontend:** React / Vite — Vercel  
**Backend:** FastAPI — Render  
**Database:** PostgreSQL — Neon  
**AI Providers:** Gemini + Groq  
**3D Engine:** Existing Three.js engine  
**Target Markets:** Pakistan + International  
**Development Approach:** Phase-by-phase implementation using Claude Code

---

# 1. PROJECT VISION & FINAL PRODUCT

Naksha AI will be a professional AI-assisted architectural planning platform.

A user should be able to enter plot dimensions, location, building type, floors, rooms, requirements and design preferences, then receive a technically coherent architectural design.

## Final product capabilities

1. AI architectural consultation.
2. Plot and site configuration.
3. Accurate 2D floor-plan generation.
4. Constraint-based room layout and optimization.
5. Multi-storey building planning.
6. Doors, windows and wall connectivity.
7. Complete 3D house visualization.
8. Exterior elevations and roof design.
9. Interior furniture and fixtures.
10. Interactive 2D editing.
11. Synchronized 2D and 3D views.
12. Architectural drawings and exports.
13. Material and construction cost estimation.
14. Local building-bylaw assistance.
15. Project save, load and management.
16. User credits and AI usage tracking.
17. Subscription plans and credit packages.
18. Secure online payments.
19. Admin dashboard and business management.
20. Marketing, analytics and customer support.
21. Mobile-friendly web experience and mobile app readiness.

**Final quality target:** A user should be able to create, inspect, edit, save and export a complete building design—not merely receive a decorative AI-generated picture.

---

# 2. SCOPE-FREEZE RULES

The following rules apply throughout development.

- No unnecessary rewrites of existing working systems.
- No rebuilding completed authentication, database, payment or deployment features without an audit-proven reason.
- No random LLM-generated final architectural coordinates.
- No separate geometry implementations for 2D and 3D.
- One Canonical Building Model (CBM) will be the authoritative building representation.
- AI will interpret requirements and suggest design constraints; deterministic geometry services will produce and validate the building geometry.
- Existing Three.js will be improved rather than replaced without a demonstrated technical need.
- No database reset, destructive cleanup or deletion of user data.
- No production environment changes without explicit approval.
- No deployment, commit or push without explicit approval.
- Every phase must have tests, a report and a clear pass/fail decision.
- Do not start the next phase until the previous phase's acceptance criteria pass.

## Change-control policy

This is the approved baseline scope. Do not add optional features, new modules or alternative technology stacks during implementation.

Only these can justify work outside the planned sequence:
- A confirmed bug blocking an acceptance criterion.
- A security vulnerability.
- A production reliability issue.
- A legal, payment-provider or platform requirement necessary for launch.

Such work must be recorded as a correction to the existing scope, not used to expand the product.

---

# 3. PHASE 0 — PROJECT BASELINE & INDEPENDENT VERIFICATION

**Purpose:** Confirm the actual state of the deployed project before further implementation.

### Tasks

1. Audit the frontend repository.
2. Audit the backend repository.
3. Review existing API routes and contracts.
4. Review database models and migrations.
5. Review authentication and authorization.
6. Review AI provider configuration.
7. Review credits and usage tracking.
8. Review payment integration.
9. Review existing 2D and 3D engines.
10. Review project save/load functionality.
11. Review PDF/DXF export.
12. Review Vercel and Render deployment configuration.
13. Identify existing tests and coverage.
14. Identify unfinished or disconnected features.
15. Document all production environment dependencies.

### Current known status

- Frontend is deployed on Vercel.
- Backend is deployed on Render.
- PostgreSQL is hosted on Neon.
- Gemini and Groq integrations exist.
- Existing 2D SVG canvas and Three.js 3D renderer exist.
- Initial CBM schemas and legacy adapter have been implemented according to the Phase 1 report.

### Required gate

The independent Phase 1 CBM verification report must be reviewed before proceeding to Phase 2.

### Deliverables

- `NAKSHA_AI_MASTER_BASELINE_AUDIT.md`
- `NAKSHA_AI_PHASE1_INDEPENDENT_VERIFICATION_REPORT.md`
- Existing feature inventory.
- Production dependency inventory.
- Critical bug and integration list.

**Acceptance:** Actual implementation status is established from source code and tests, not merely previous implementation reports.

---

# 4. PHASE 1 — CANONICAL BUILDING MODEL (CBM)

**Purpose:** Establish one reliable building model used by the entire application.

### Tasks

1. Finalize CBM schemas.
2. Standardize units and coordinate conventions.
3. Establish stable IDs for every architectural element.
4. Define site and plot geometry.
5. Define building levels and elevations.
6. Define room polygons.
7. Define wall segments and connectivity.
8. Define wall-centric doors and windows.
9. Define slabs and ceilings.
10. Define stair geometry and floor connections.
11. Define roof geometry.
12. Define materials and architectural metadata.
13. Validate model serialization and deserialization.
14. Maintain legacy API compatibility through adapters.
15. Define versioning and model migration strategy.

### Critical requirements

- No duplicate shared walls.
- Every room belongs to a valid level.
- Every opening references an existing wall.
- Every wall belongs to a valid level.
- Openings must fit within their host wall.
- Irregular room polygons must be represented correctly.
- Multi-storey buildings must preserve floor relationships.
- Legacy projects must remain readable.

### Deliverables

- Final CBM schema.
- CBM validation service.
- Legacy compatibility adapter.
- Schema reference documentation.
- Automated tests.

**Acceptance:** Existing projects remain compatible and CBM can represent a complete multi-storey building without ambiguous geometry.

---

# 5. PHASE 2 — ARCHITECTURAL GEOMETRY & CONSTRAINT ENGINE

**Purpose:** Solve the root cause of inaccurate 2D plans.

The LLM must not directly decide arbitrary final room coordinates.

### 2.1 Plot and site engine

- Plot width and length.
- Plot boundary polygon.
- Setbacks.
- Buildable footprint.
- Building coverage.
- Floor-area calculations.
- Orientation and entrance position.
- Site access and circulation.

### 2.2 Room constraint engine

- Minimum and maximum room dimensions.
- Room area constraints.
- Room aspect ratios.
- Room adjacency.
- Privacy requirements.
- Natural-light requirements.
- Ventilation requirements.
- Corridor and circulation constraints.
- Wet-area grouping.
- Staircase placement.
- Floor-specific room requirements.

### 2.3 Geometry validation

- Polygon validity.
- Self-intersection detection.
- Room overlap detection.
- Wall intersection detection.
- Shared-wall detection.
- Boundary containment.
- Minimum passage width.
- Opening bounds.
- Door/window collision checks.
- Floor-to-floor alignment.

Use robust computational geometry, with Shapely as the backend geometry authority where appropriate.

### 2.4 Layout generation and optimization

1. Convert the architectural brief into structured constraints.
2. Generate layout candidates.
3. Run geometry validation.
4. Score candidates against requirements.
5. Repair invalid candidates where possible.
6. Reject candidates that cannot be repaired.
7. Return the best valid design with a validation report.

### Deliverables

- `constraint_engine.py`
- `geometry_engine.py`
- `layout_optimizer.py`
- `geometry_validation.py`
- Unit and integration tests.

**Acceptance:** The engine can generate and validate non-overlapping, dimensionally valid room layouts instead of relying on post-generation coordinate clamping.

---

# 6. PHASE 3 — AI ARCHITECTURAL GENERATION

**Purpose:** Connect AI reasoning with the deterministic architectural engine.

### AI workflow

1. User enters requirements.
2. AI interprets the requirements.
3. AI identifies missing information.
4. AI produces a structured architectural brief.
5. The constraint engine generates valid layouts.
6. AI can explain or compare valid alternatives.
7. The geometry engine validates the selected design.
8. CBM stores the final design.
9. The frontend displays the result.

### Model routing

- Gemini Flash-Lite or suitable Groq model: simple interpretation and low-complexity requests.
- Gemini Flash or suitable Groq model: complex architectural reasoning.
- Deterministic engine: final geometry and validation.
- Three.js: 3D rendering.

Model availability, cost and quality must be tested before fixing routing rules.

### AI capabilities

- Residential design.
- Commercial layouts.
- Multi-storey planning.
- Room arrangement suggestions.
- Design improvements.
- Requirement clarification.
- Alternative layout comparison.
- Architectural explanations.
- Design revision assistance.

### Reliability requirements

- Timeouts.
- Retry limits.
- Provider fallback.
- Structured output validation.
- Malformed response handling.
- Usage and token tracking.
- Request IDs and traceability.
- Clear user-facing errors.

### Deliverables

- AI architectural orchestration service.
- Structured prompt and response schemas.
- Provider routing.
- Candidate scoring and repair integration.
- Regression tests.

**Acceptance:** AI generates structured requirements and valid design candidates through the geometry engine; it cannot bypass final geometry validation.

---

# 7. PHASE 4 — COMPLETE 2D ARCHITECTURAL ENGINE

**Purpose:** Produce professional, editable 2D floor plans.

### Tasks

1. Render rooms from CBM polygons.
2. Render unique walls without duplicate shared segments.
3. Render doors with correct wall attachment and swing.
4. Render windows and ventilators in correct wall positions.
5. Display room names and dimensions.
6. Display room areas.
7. Display plot boundaries and setbacks.
8. Display corridors and stairs.
9. Display floor-specific plans.
10. Add dimension lines and architectural annotations.
11. Add zoom, pan and selection.
12. Add room resizing and movement.
13. Add wall editing.
14. Add door/window editing.
15. Add undo and redo.
16. Add snapping and alignment.
17. Add grid and measurement tools.
18. Add validation feedback during editing.

### Critical architecture

The 2D editor must update the CBM, not maintain an independent legacy-only building representation.

### Deliverables

- Professional 2D editor.
- Editing and validation services.
- CBM synchronization.
- Editor regression tests.

**Acceptance:** Users can edit a building plan without breaking dimensions, wall connectivity, room relationships or opening placement.

---

# 8. PHASE 5 — COMPLETE 3D ARCHITECTURAL ENGINE

**Purpose:** Render a complete building, not disconnected room boxes.

Continue with the existing Three.js engine.

### 3D building structure

1. Site and ground.
2. Foundation and plinth.
3. Floor slabs.
4. Exterior walls.
5. Interior walls.
6. Real wall openings.
7. Doors and frames.
8. Windows and frames.
9. Stairs connecting floors.
10. Ceilings.
11. Roof structure.
12. Roof coverings.
13. Parapets and boundary walls.
14. Balconies and terraces.
15. Entrance and porch.
16. Exterior facade.
17. Interior furniture and fixtures.
18. Lighting and materials.

### Required corrections

- Eliminate duplicated shared walls.
- Avoid visible wall seams.
- Replace floating door/window meshes with actual wall openings.
- Improve slab and ceiling geometry.
- Build connected stairs between levels.
- Align floors, walls and openings.
- Ensure roof covers the complete building.
- Render all storeys together.
- Maintain consistent building dimensions.

### 3D user experience

- Orbit.
- Zoom.
- Pan.
- First-person walkthrough.
- Floor visibility controls.
- Interior/exterior viewing.
- Material changes.
- Lighting controls.
- Full-building view.
- Individual floor view.

### 2D/3D synchronization

Both views must consume the same CBM.

A change in 2D must update 3D. A supported 3D edit must update the same model.

### Deliverables

- Unified 3D renderer.
- Parametric wall and opening engine.
- Multi-storey support.
- Roof and stair modules.
- 2D/3D synchronization tests.

**Acceptance:** A complete multi-storey house can be viewed as one connected building, with correct walls, floors, openings, stairs and roof.

---

# 9. PHASE 6 — ARCHITECTURAL DRAWINGS & EXPORTS

**Purpose:** Make designs useful beyond the visual editor.

### Drawing set

- Ground floor plan.
- Upper floor plans.
- Roof plan.
- Front elevation.
- Rear elevation.
- Side elevations.
- Building sections.
- Staircase details.
- Door schedule.
- Window schedule.
- Room area schedule.
- Plot and setback information.

### Export formats

- PDF drawing set.
- DXF drawings.
- High-resolution plan images.
- 3D model export where supported.
- Project data export.

IFC/BIM export can be introduced through IfcOpenShell after the canonical model and geometry are stable.

### Drawing quality

- Consistent scale.
- Dimension accuracy.
- Line weights.
- Labels.
- North arrow where applicable.
- Title block.
- Project information.
- Drawing revision and date.

**Acceptance:** Exported drawings must match the validated CBM and must not contain geometry different from the application preview.

---

# 10. PHASE 7 — MATERIAL & COST ESTIMATION

**Purpose:** Derive quantities from actual validated geometry.

### Estimation categories

- Excavation.
- Foundation.
- Concrete.
- Cement.
- Sand.
- Aggregate.
- Brick/block masonry.
- Steel reinforcement.
- Plaster.
- Flooring.
- Paint.
- Doors.
- Windows.
- Roofing.
- Electrical allowances.
- Plumbing allowances.

### Requirements

1. Calculate quantities from CBM.
2. Use configurable construction assumptions.
3. Support regional material rates.
4. Separate quantities from market prices.
5. Show assumptions and calculation details.
6. Support manual rate adjustments.
7. Generate downloadable estimates.
8. Keep estimates versioned with the design.

### Pakistan and international markets

- Pakistan-specific units and rate configuration.
- International measurement and currency support.
- Region-specific pricing profiles.

**Acceptance:** Estimates are reproducible from the model and clearly identify assumptions; AI-generated guesses must not be presented as verified quantities.

---

# 11. PHASE 8 — BUILDING BYLAWS & LOCATION SUPPORT

**Purpose:** Provide responsible, location-aware planning assistance.

### Tasks

1. Define supported jurisdictions.
2. Build a source-backed bylaw rules database.
3. Store rule source, jurisdiction and effective date.
4. Configure setbacks.
5. Configure building coverage.
6. Configure floor-area ratio.
7. Configure height and floor limits.
8. Configure parking and ventilation rules.
9. Configure applicable room and safety requirements.
10. Run checks against the CBM.
11. Display violations and warnings.
12. Explain which inputs or rules produced each result.

### Important policy

Never claim universal or guaranteed legal compliance. Only report compliance against supported, verified rules and clearly state when a rule or jurisdiction is not covered.

**Acceptance:** Every compliance result is traceable to a configured jurisdiction and rule source.

---

# 12. PHASE 9 — PROJECT, USER & PLATFORM COMPLETION

**Purpose:** Ensure the complete product workflow works reliably.

### User account

- Registration.
- Login.
- Password reset.
- Email verification.
- Profile management.
- Account security.
- Session management.

### Project management

- Create project.
- Save project.
- Load project.
- Rename project.
- Duplicate project.
- Delete project with confirmation.
- Project history.
- Design revisions.
- Export project.
- Ownership and access control.

### Credits

- Credit balance.
- Credit usage history.
- AI operation costs.
- Atomic credit deduction.
- Failed-request refunds.
- Idempotency.
- Abuse prevention.
- Admin credit adjustments with audit logs.

### Collaboration

- Existing collaboration functionality must be audited.
- Verify project permissions.
- Verify real-time updates.
- Verify conflict handling.
- Verify saved changes and reconnection.

### Admin dashboard

- User management.
- Project monitoring.
- Subscription management.
- Payment and transaction records.
- Credit management.
- AI usage and provider costs.
- Revenue analytics.
- Refund management.
- Support and issue tracking.
- System health.
- Audit logs.
- Feature configuration.

**Acceptance:** A user can complete the entire account-to-project-to-export journey without losing data or bypassing permissions.

---

# 13. PHASE 10 — SUBSCRIPTIONS, CREDITS & MONETIZATION

**Purpose:** Prepare a complete commercial billing system.

## Proposed subscription plans

These are initial pricing proposals and must be validated against actual usage costs before launch.

| Plan | International price | Pakistan price |
|---|---:|---:|
| Free | $0 | Free |
| Starter | $7/month | Rs 1,499/month |
| Pro | $19/month | Rs 4,499/month |
| Architect | $49/month | Rs 11,999/month |
| Studio | $129/month | Rs 29,999/month |

### Proposed credit allocation

| Plan | Monthly credits |
|---|---:|
| Free | 10 |
| Starter | 80 |
| Pro | 300 |
| Architect | 1,000 |
| Studio | 3,000 |

### Proposed operation costs

| Operation | Credits |
|---|---:|
| AI consultation | 2 |
| Floor-plan generation | 8 |
| Design revision | 3 |
| Material estimate | 3 |
| Design improvement | 2 |
| AI-assisted repair | 4 |
| High-quality server render | 5 |

Ordinary client-side 3D viewing and deterministic geometry operations should not consume AI credits.

### Subscription functionality

- Monthly subscriptions.
- Annual subscriptions.
- Plan upgrades.
- Plan downgrades.
- Cancellation.
- Renewal.
- Grace period.
- Failed payment handling.
- Subscription expiry.
- Credit renewal.
- Credit expiry policy.
- Credit pack purchases.
- Invoice and receipts.
- Payment history.
- Refund workflow.
- Webhook verification.
- Duplicate webhook protection.
- Subscription entitlement enforcement.

### Payment gateway strategy

Audit and preserve the existing Stripe/JazzCash/Easypaisa integration where technically and commercially suitable.

Before activation:
- Verify provider eligibility for the business and country.
- Verify supported currencies.
- Verify recurring billing support.
- Verify international card acceptance.
- Verify settlement and withdrawal procedures.
- Verify refund and dispute processes.
- Verify fees and transaction limits.

Do not assume every gateway supports automatic recurring subscriptions. Where recurring billing is unavailable, define a supported manual-renewal workflow rather than pretending it is automated.

### Billing security

- Server-side plan enforcement.
- Server-side credit calculation.
- Signed webhook verification.
- Idempotent payment processing.
- Immutable transaction records.
- No client-side authority over balances.
- Admin audit trail.

**Acceptance:** Test payments, renewals, failures, cancellation, refunds and credit allocation all behave correctly before real customer billing is enabled.

---

# 14. PHASE 11 — UI/UX, WEBSITE & MOBILE EXPERIENCE

**Purpose:** Deliver a polished, understandable customer experience.

### Main website

- Landing page.
- Product features.
- How it works.
- Example designs.
- Pricing.
- FAQ.
- Contact.
- Help center.
- Terms and privacy.
- Sign-up and login.

### Application interface

- Dashboard.
- New project workflow.
- Plot configuration.
- AI requirements form.
- Generation progress.
- 2D editor.
- 3D viewer.
- Drawing exports.
- Cost estimation.
- Credit balance.
- Subscription management.
- Profile and settings.

### Mobile experience

- Responsive layouts.
- Touch-friendly controls.
- Mobile 2D viewing and editing.
- Mobile 3D navigation.
- Upload and download support.
- Reliable authentication.
- Payment flow compatibility.

### Mobile app

Audit the intended mobile delivery approach and existing app status. Complete the app integration, authentication, API connectivity, project workflows, billing behavior and store-release requirements without duplicating backend business logic.

**Acceptance:** Core user journeys work on desktop, tablet and mobile; the mobile app uses the same secure backend and entitlement rules.

---

# 15. PHASE 12 — SECURITY, RELIABILITY & PERFORMANCE

**Purpose:** Make the platform safe for paying customers.

### Security

- Authentication and authorization review.
- API input validation.
- Rate limiting.
- Ownership checks.
- Payment webhook security.
- Secrets management.
- CORS review.
- File upload validation.
- SQL injection protection.
- XSS protection.
- CSRF review where applicable.
- Dependency vulnerability review.
- Admin privilege controls.
- Audit logging.

### Reliability

- API timeout handling.
- AI provider outage handling.
- Retry and fallback limits.
- Database connection management.
- Background task reliability.
- WebSocket recovery.
- Error monitoring.
- Backups.
- Restore testing.
- Health checks.
- Incident procedures.

### Performance

- Large-plan rendering.
- Complex polygon performance.
- 3D model optimization.
- Lazy loading.
- API response time.
- Database query optimization.
- File export performance.
- Mobile performance.

### Testing

- Unit tests.
- Integration tests.
- API tests.
- Geometry regression tests.
- Frontend tests.
- Payment sandbox tests.
- Security tests.
- End-to-end tests.
- Cross-browser tests.
- Mobile tests.
- Load tests.

**Acceptance:** Critical user journeys pass; no known critical security issue remains; backup restoration and failure recovery have been tested.

---

# 16. PHASE 13 — FINAL ARCHITECTURAL QUALITY BENCHMARK

**Purpose:** Prove the complete product works against real design scenarios.

### Primary benchmark

Start with one 5 Marla double-storey residential house.

Test:

1. Plot and setback configuration.
2. Ground-floor layout.
3. Upper-floor layout.
4. Room dimensions and areas.
5. Shared walls.
6. Doors and windows.
7. Staircase connectivity.
8. Slabs and ceilings.
9. Complete roof.
10. Exterior elevation.
11. 2D/3D synchronization.
12. Drawing exports.
13. Material estimate.
14. Save and reload.

### Additional benchmark scenarios

- 3 Marla residential.
- 7 Marla residential.
- 10 Marla residential.
- 1 Kanal residential.
- Single-storey building.
- Multi-storey building.
- Commercial building.
- Irregular plot.
- User-edited design.
- Invalid or incomplete user requirements.

### Quality gate

Each scenario must have:
- Expected inputs.
- Geometry validation results.
- Screenshots or test artifacts.
- 2D output.
- 3D output.
- Export validation.
- Regression tests.

**Acceptance:** No critical geometry, connectivity, rendering or data-loss defect in the approved benchmark scenarios.

---

# 17. PHASE 14 — PRODUCTION READINESS & RELEASE

**Purpose:** Prepare the existing Vercel and Render deployments for real users.

### Deployment preparation

- Verify production environment variables.
- Verify API base URLs.
- Verify CORS.
- Verify database migrations.
- Verify database connectivity.
- Verify AI provider keys.
- Verify payment provider credentials.
- Verify email delivery.
- Verify file storage.
- Verify frontend/backend compatibility.
- Verify production logs.
- Verify health endpoints.

### Operational preparation

- Domain and DNS review.
- SSL verification.
- Error monitoring.
- Analytics.
- Database backup schedule.
- Restore procedure.
- Support email.
- Incident response.
- Release checklist.
- Rollback procedure.

### Launch environments

1. Development.
2. Staging or controlled pre-production validation.
3. Production.

No live payment or production migration should be enabled until its specific acceptance tests pass.

### Deliverables

- Production readiness report.
- Deployment checklist.
- Rollback instructions.
- Monitoring checklist.
- Release notes.

**Acceptance:** Production configuration and critical workflows are verified before public release.

---

# 18. PHASE 15 — LEGAL, BUSINESS & CUSTOMER OPERATIONS

**Purpose:** Make the service commercially and operationally ready.

### Business documents

- Terms of Service.
- Privacy Policy.
- Subscription and billing terms.
- Refund and cancellation policy.
- Credit usage policy.
- Acceptable use policy.
- AI-generated design disclaimer.
- Architectural and construction responsibility disclaimer.
- Data retention and deletion policy.

### Customer operations

- Support email.
- Contact form.
- Help center.
- FAQs.
- Billing support.
- Bug-report process.
- Customer feedback process.
- Account deletion requests.
- Refund handling.

### Business controls

- Revenue tracking.
- Payment reconciliation.
- AI cost tracking.
- Subscription churn tracking.
- Credit liability tracking.
- Refund and chargeback monitoring.
- Provider invoices.
- Tax and accounting review.

**Acceptance:** Customers can understand what they are buying, how billing works, what the platform guarantees and how to obtain support.

---

# 19. PHASE 16 — MARKETING & CUSTOMER ACQUISITION

**Purpose:** Launch Naksha AI with a measurable customer acquisition strategy.

## 19.1 Brand and positioning

- Finalize brand identity.
- Finalize logo and visual system.
- Define product positioning.
- Define Pakistan and international audiences.
- Prepare product screenshots and demonstration videos.
- Establish clear differentiation from existing floor-plan and 3D design tools.

## 19.2 Website SEO

- Technical SEO.
- Sitemap.
- Robots.txt.
- Search Console.
- Analytics.
- Page metadata.
- Structured data where applicable.
- Fast landing pages.
- Product documentation.
- Architectural planning articles.
- Location-specific content only where rules are verified.

## 19.3 Content marketing

- Complete 2D-to-3D demonstrations.
- Plot-size examples.
- House-design tutorials.
- Before/after design examples.
- Material estimate demonstrations.
- Product walkthrough videos.
- YouTube content.
- Social media content.

## 19.4 Social media

- Facebook.
- Instagram.
- YouTube.
- TikTok.
- LinkedIn.
- Relevant architectural and construction communities.

## 19.5 Paid marketing

- Google Search campaigns.
- Meta campaigns.
- Retargeting.
- Landing-page experiments.
- Conversion tracking.
- Cost-per-lead measurement.
- Customer acquisition cost measurement.

Begin with a controlled budget and measure conversions before increasing spend.

## 19.6 Partnerships

- Architects.
- Interior designers.
- Construction companies.
- Builders and developers.
- Real-estate professionals.
- Architecture institutes.
- Design studios.

## 19.7 Launch campaigns

- Private beta.
- Feedback collection.
- Public launch.
- Early-adopter offers.
- Referral program.
- Case studies.
- Customer testimonials with permission.

### Marketing measurement

Track:
- Website visitors.
- Sign-ups.
- First project created.
- First successful plan.
- Free-to-paid conversion.
- Subscription revenue.
- Customer acquisition cost.
- Retention.
- Churn.
- Refunds.
- AI cost per active customer.

**Acceptance:** Marketing campaigns have working analytics and measurable acquisition/conversion results.

---

# 20. PHASE 17 — POST-LAUNCH OPERATIONS

**Purpose:** Keep the platform stable and profitable after release.

### Daily/weekly monitoring

- API uptime.
- Frontend availability.
- AI provider availability.
- Generation success rate.
- Geometry validation failures.
- Payment failures.
- Subscription renewals.
- Credit consumption.
- Database health.
- Error rates.
- Customer support volume.

### Business monitoring

- Monthly recurring revenue.
- Annual recurring revenue.
- Active subscribers.
- Free users.
- Paid conversion.
- Churn.
- Refund rate.
- AI cost per user.
- Gross margin.
- Marketing return.

### Operational rules

- Fix production bugs promptly.
- Monitor AI provider price changes.
- Monitor payment gateway changes.
- Review security alerts.
- Verify backups.
- Review customer feedback.
- Maintain regression tests.
- Do not introduce unapproved product scope.

**Acceptance:** The product has documented ownership, monitoring, support and incident-handling procedures.

---

# 21. FINAL RELEASE GATES

Naksha AI cannot be declared production-ready merely because it is deployed.

All of these gates must pass:

| Gate | Required result |
|---|---|
| Architecture | CBM is authoritative |
| Geometry | Validated layouts and constraints |
| AI | Structured AI-to-engine workflow |
| 2D | Accurate editable plans |
| 3D | Complete connected building |
| Synchronization | 2D and 3D use the same model |
| Drawings | Correct PDF/DXF exports |
| Estimation | Geometry-based quantities |
| Bylaws | Source-backed supported rules |
| Projects | Reliable save/load |
| Accounts | Secure authentication and permissions |
| Credits | Correct server-side accounting |
| Payments | Verified provider workflows |
| Subscriptions | Correct entitlement and renewal behavior |
| Mobile | Core workflows usable on mobile |
| Security | No unresolved critical vulnerability |
| Performance | Approved benchmark performance |
| Operations | Monitoring and backups verified |
| Legal | Required policies published |
| Marketing | Analytics and launch campaigns ready |

---

# 22. DEVELOPMENT EXECUTION RULES

Claude Code must work on one approved phase at a time.

For every phase:

1. Read the master roadmap.
2. Audit the current implementation.
3. Identify exact files and dependencies.
4. Prepare an implementation plan.
5. Implement only the approved phase.
6. Run relevant tests.
7. Run regression tests.
8. Review security and backward compatibility.
9. Create a detailed implementation report.
10. Stop and wait for approval.

### Required report format

- Phase name.
- Objective.
- Existing state.
- Files inspected.
- Files created.
- Files modified.
- Database changes.
- API changes.
- Tests executed.
- Exact test results.
- Security review.
- Backward compatibility.
- Known limitations.
- Acceptance criteria status.
- Final verdict: PASS / PASS WITH CONDITIONS / FAIL.

### Forbidden without explicit permission

- Production deployment.
- Production database migration.
- Environment variable modification.
- Git commit.
- Git push.
- Destructive database operations.
- Deleting existing functionality.
- Replacing existing technology stacks.
- Expanding approved scope.

---

# 23. FINAL PROJECT COMPLETION DEFINITION

Naksha AI will be considered complete when:

1. A user can register and log in.
2. A user can configure a plot and building requirements.
3. AI can interpret the requirements.
4. The geometry engine generates a valid architectural layout.
5. The user can edit the 2D plan.
6. The 3D engine renders the complete building.
7. All floors, stairs, walls, openings and roof connect correctly.
8. Changes remain synchronized between 2D and 3D.
9. The user can save and reopen projects.
10. The user can generate professional drawing exports.
11. The user can view a geometry-based material estimate.
12. Supported bylaws can be checked with traceable rules.
13. Credits are accounted for correctly.
14. Customers can purchase subscriptions and credits.
15. Payment and renewal workflows are verified.
16. Admin can manage the business.
17. The mobile experience works.
18. Security, performance and reliability gates pass.
19. Legal and customer support materials are ready.
20. Marketing analytics and launch campaigns are operational.

**FINAL RULE: This document is the approved baseline roadmap. Complete it phase by phase. Do not add new product scope during implementation. Fix only issues required to satisfy the stated acceptance criteria or production safety requirements.**