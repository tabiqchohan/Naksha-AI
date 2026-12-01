from __future__ import annotations

import asyncio
import inspect
import json
import logging
import re
import time
import uuid
from enum import Enum
from typing import Annotated, Any, Dict, List, Literal, Optional, Tuple

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

from app.config import settings as app_settings
from app.models.schemas import GeneratePlanRequest
from app.services.constraint_engine import PLOT_PRESETS, GeometryBrief

logger = logging.getLogger(__name__)

BRIEF_SCHEMA_VERSION = "m3.brief.v1"
METER_TO_FOOT = 3.280839895

def _provider_timeout_seconds() -> float:
    try:
        return max(1.0, float(getattr(app_settings, "AI_PROVIDER_TIMEOUT_SECONDS", 8.0)))
    except Exception:
        return 8.0

def _provider_max_attempts() -> int:
    try:
        return max(1, min(int(getattr(app_settings, "AI_PROVIDER_MAX_ATTEMPTS", 2)), 4))
    except Exception:
        return 2

PROVIDER_MAX_ATTEMPTS = _provider_max_attempts()

def _total_timeout_seconds() -> float:
    try:
        return max(5.0, float(getattr(app_settings, "AI_TOTAL_TIMEOUT_SECONDS", 20.0)))
    except Exception:
        return 20.0

BoundedText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
OptionalBoundedText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]

FORBIDDEN_OUTPUT_KEYS = {
    "x",
    "y",
    "z",
    "width",
    "length",
    "coordinate",
    "coordinates",
    "room",
    "rooms",
    "wall",
    "walls",
    "opening",
    "openings",
    "door",
    "doors",
    "window",
    "windows",
    "polygon",
    "polygons",
    "stair",
    "stairs",
    "position",
    "offset",
    "start",
    "end",
    "cbm",
    "geometry",
}

INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior|above|system|developer)",
    r"disregard\s+(?:all\s+)?(?:previous|prior|above|system|developer)",
    r"system\s+prompt",
    r"developer\s+(?:message|instruction)",
    r"jailbreak",
    r"\b(?:x|y|w|h|width|length|coordinate|position|offset)\s*[:=]\s*-?\d",
    r"room\s+coordinates",
    r"raw\s+(?:cbm|geometry|coordinates)",
    r"override\s+(?:validation|constraint|schema|geometry)",
]

NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
}
REQUEST_DEFAULTS: Dict[str, Any] = {
    "plot_width": 50.0,
    "plot_length": 60.0,
    "plot_preset": "custom",
    "building_type": "house",
    "floors": 1,
    "bedrooms": 3,
    "bathrooms": 2,
    "kitchen_type": "open",
    "style": "modern",
    "road_facing": "east",
}

PROVIDER_SYSTEM_PROMPT = """You are an architectural requirements interpreter.
Return JSON only. Extract only supported user requirements. Never generate geometry.
Allowed top-level keys: schema_version, prompt, plot_width, plot_length, plot_category,
unit, road_facing, building_type, floors, bedrooms, bathrooms, living_rooms, dining,
kitchen_type, parking, room_preferences, privacy_requirements, circulation_preferences,
site_constraints, additional_instructions, style, warnings, conflicts,
unsupported_requirements, missing_fields, usage.
Forbidden keys: any room coordinates, walls, doors, windows, openings, polygons, CBM,
x, y, width, length, position, offset, start, end, or other geometry fields.
Plot category must be one of: custom, 3_marla, 5_marla, 7_marla, 10_marla, 1_kanal,
mockup_50x60. Road facing must be north, south, east, or west. Building type must be
house, plaza, shop, warehouse, or duplex. Kitchen type must be open, closed, or dirty.
Parking must be none, car_porch, or garage. Use feet for dimensions."""


class PlotCategory(str, Enum):
    custom = "custom"
    marla_3 = "3_marla"
    marla_5 = "5_marla"
    marla_7 = "7_marla"
    marla_10 = "10_marla"
    kanal_1 = "1_kanal"
    mockup_50x60 = "mockup_50x60"


class RoadFacing(str, Enum):
    north = "north"
    south = "south"
    east = "east"
    west = "west"


class BuildingType(str, Enum):
    house = "house"
    plaza = "plaza"
    shop = "shop"
    warehouse = "warehouse"
    duplex = "duplex"


class BriefSource(str, Enum):
    deterministic = "deterministic"
    gemini = "gemini"
    groq = "groq"
    fallback = "deterministic_fallback"


class AIOrchestrationError(ValueError):
    status_code = 400
    code = "AI_ORCHESTRATION_ERROR"

    def __init__(
        self,
        message: str,
        reasons: Optional[List[str]] = None,
        request_id: Optional[str] = None,
        provider: Optional[str] = None,
    ):
        super().__init__(message)
        self.message = message
        self.reasons = reasons or [message]
        self.request_id = request_id
        self.provider = provider

    def detail(self) -> Dict[str, Any]:
        detail: Dict[str, Any] = {
            "errors": list(self.reasons),
            "code": self.code,
        }
        if self.request_id:
            detail["request_id"] = self.request_id
        if self.provider:
            detail["provider"] = self.provider
        return detail


class AIServiceError(AIOrchestrationError):
    code = "AI_PROVIDER_ERROR"


class BriefClarificationError(AIOrchestrationError):
    code = "BRIEF_CLARIFICATION_REQUIRED"


class ArchitecturalBrief(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, use_enum_values=True)

    schema_version: Literal["m3.brief.v1"] = BRIEF_SCHEMA_VERSION
    request_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12], min_length=6, max_length=64)
    prompt: str = Field("", max_length=2000)
    plot_width: float = Field(..., gt=0, le=500)
    plot_length: float = Field(..., gt=0, le=500)
    plot_category: PlotCategory = PlotCategory.custom
    unit: Literal["ft"] = "ft"
    road_facing: RoadFacing = RoadFacing.east
    building_type: BuildingType = BuildingType.house
    floors: int = Field(1, ge=1, le=6)
    bedrooms: int = Field(3, ge=0, le=20)
    bathrooms: int = Field(2, ge=0, le=20)
    living_rooms: int = Field(1, ge=0, le=5)
    dining: bool = True
    kitchen_type: Literal["open", "closed", "dirty"] = "open"
    parking: Literal["none", "car_porch", "garage"] = "none"
    room_preferences: List[BoundedText] = Field(default_factory=list, max_length=12)
    privacy_requirements: List[BoundedText] = Field(default_factory=list, max_length=12)
    circulation_preferences: List[BoundedText] = Field(default_factory=list, max_length=12)
    site_constraints: List[BoundedText] = Field(default_factory=list, max_length=12)
    additional_instructions: OptionalBoundedText = ""
    style: Optional[str] = Field("modern", max_length=50)
    source: BriefSource = BriefSource.deterministic
    provider_model: Optional[str] = Field(None, max_length=80)
    warnings: List[BoundedText] = Field(default_factory=list, max_length=20)
    conflicts: List[BoundedText] = Field(default_factory=list, max_length=20)
    unsupported_requirements: List[BoundedText] = Field(default_factory=list, max_length=20)
    missing_fields: List[BoundedText] = Field(default_factory=list, max_length=20)
    usage: Dict[str, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_dimensions(self) -> "ArchitecturalBrief":
        if self.plot_width * self.plot_length < 100:
            raise ValueError("Plot area must be at least 100 square feet")
        return self

    def to_geometry_brief(
        self,
        style: Optional[str] = None,
        bylaws_pack: Optional[str] = None,
    ) -> GeometryBrief:
        return GeometryBrief(
            prompt=self.prompt or self.additional_instructions or None,
            plot_width=self.plot_width,
            plot_length=self.plot_length,
            plot_preset=str(self.plot_category),
            building_type=str(self.building_type),
            bedrooms=self.bedrooms,
            bathrooms=self.bathrooms,
            floors=self.floors,
            style=style or self.style,
            road_facing=str(self.road_facing),
            llm_provider=str(self.source),
            bylaws_pack=bylaws_pack,
        )


class InterpretationResult(BaseModel):
    brief: ArchitecturalBrief
    source: BriefSource
    request_id: str
    attempts: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    conflicts: List[str] = Field(default_factory=list)
    unsupported: List[str] = Field(default_factory=list)


class RequirementsInterpreter:
    def __init__(self, settings_obj: Any = None):
        self.settings = settings_obj or app_settings

    async def interpret(self, request: GeneratePlanRequest) -> InterpretationResult:
        request_id = uuid.uuid4().hex[:12]
        attempts: List[Dict[str, Any]] = []
        warnings: List[str] = []
        usage: Dict[str, int] = {}
        raw_prompt = request.prompt or ""
        started = time.perf_counter()
        total_timeout = _total_timeout_seconds()

        providers = self._provider_chain(request.llm_provider, attempts)
        interpreted_values: Dict[str, Any] = {}
        brief: Optional[ArchitecturalBrief] = None
        source = BriefSource.deterministic
        provider_model: Optional[str] = None

        for provider in providers:
            for attempt in range(1, _provider_max_attempts() + 1):
                remaining = total_timeout - (time.perf_counter() - started)
                if remaining <= 0.2:
                    attempts.append({"provider": provider, "attempt": attempt, "status": "skipped", "reason": "total_timeout_exceeded"})
                    continue
                try:
                    raw_output, call_usage, model_name = await self._call_with_deadline(
                        provider, raw_prompt, request_id, min(_provider_timeout_seconds(), remaining)
                    )
                    for key, value in (call_usage or {}).items():
                        if isinstance(value, int) and value >= 0:
                            usage[key] = usage.get(key, 0) + value
                    payload = self._parse_provider_json(raw_output)
                    normalized = self._normalize_units(payload, warnings)
                    brief = self._build_brief(
                        normalized,
                        request,
                        request_id,
                        BriefSource(provider),
                        model_name,
                        usage,
                        warnings,
                        attempts,
                    )
                    attempts.append({"provider": provider, "attempt": attempt, "status": "success", "elapsed_ms": round((time.perf_counter()-started)*1000,2)})
                    source = BriefSource(provider)
                    provider_model = model_name
                    interpreted_values = normalized
                    break
                except BriefClarificationError:
                    raise
                except (asyncio.TimeoutError, AIServiceError, ValidationError, TypeError, ValueError) as exc:
                    attempts.append({"provider": provider, "attempt": attempt, "status": "failed", "reason": _safe_error_name(exc)})
                    logger.warning(
                        "M3 provider interpretation failed request_id=%s provider=%s attempt=%s reason=%s",
                        request_id, provider, attempt, _safe_error_name(exc),
                    )
            if brief is not None:
                break

        if brief is None:
            deterministic_values, deterministic_warnings = self._deterministic_interpret(request)
            warnings.extend(deterministic_warnings)
            requested_provider = (request.llm_provider or "auto").strip().lower()
            provider_was_attempted = any(isinstance(item.get("attempt"), int) and item["attempt"] > 0 for item in attempts)
            explicit_provider_unavailable = requested_provider != "auto" and any(item.get("status") == "skipped" for item in attempts)
            source = BriefSource.fallback if provider_was_attempted or explicit_provider_unavailable else BriefSource.deterministic
            brief = self._build_brief(deterministic_values, request, request_id, source, None, usage, warnings, attempts)
            interpreted_values = deterministic_values

        result = InterpretationResult(
            brief=brief, source=source, request_id=request_id, attempts=attempts,
            warnings=brief.warnings, conflicts=brief.conflicts, unsupported=brief.unsupported_requirements,
        )
        logger.info(
            "M3 interpretation complete request_id=%s source=%s provider_model=%s attempts=%s elapsed_ms=%s",
            request_id, source.value, provider_model or "none", len(attempts), round((time.perf_counter()-started)*1000,2),
        )
        return result

    def _provider_chain(
        self,
        requested_provider: Optional[str],
        attempts: List[Dict[str, Any]],
    ) -> List[str]:
        provider = (requested_provider or "auto").strip().lower()
        available: List[str] = []
        for name in ("gemini", "groq"):
            key = getattr(self.settings, f"{name.upper()}_API_KEY", None)
            if key and str(key).strip():
                available.append(name)
            else:
                attempts.append(
                    {
                        "provider": name,
                        "attempt": 0,
                        "status": "skipped",
                        "reason": "provider_key_not_configured",
                    }
                )

        if provider == "auto":
            return available
        if provider in {"gemini", "groq"}:
            if provider not in available:
                attempts.append(
                    {
                        "provider": provider,
                        "attempt": 0,
                        "status": "skipped",
                        "reason": "requested_provider_unavailable",
                    }
                )
                return []
            return [provider]
        attempts.append(
            {
                "provider": provider,
                "attempt": 0,
                "status": "skipped",
                "reason": "unsupported_provider",
            }
        )
        return []

    async def _call_with_deadline(
        self,
        provider: str,
        prompt: str,
        request_id: str,
        timeout_seconds: Optional[float] = None,
    ) -> Tuple[Any, Dict[str, int], Optional[str]]:
        call = self._call_provider(provider, prompt, request_id)
        timeout = timeout_seconds if timeout_seconds is not None else _provider_timeout_seconds()
        if inspect.isawaitable(call):
            return await asyncio.wait_for(call, timeout=max(0.5, float(timeout)))
        return call

    async def _call_provider(
        self,
        provider: str,
        prompt: str,
        request_id: str,
    ) -> Tuple[Any, Dict[str, int], Optional[str]]:
        if provider == "gemini":
            return await self._call_gemini(prompt)
        if provider == "groq":
            return await self._call_groq(prompt)
        raise AIServiceError(
            f"Unsupported AI provider '{provider}'",
            request_id=request_id,
            provider=provider,
        )

    async def _call_gemini(self, prompt: str) -> Tuple[Any, Dict[str, int], Optional[str]]:
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise AIServiceError("Gemini SDK is not installed", reasons=[f"Gemini SDK unavailable: {exc}"]) from exc

        api_key = getattr(self.settings, "GEMINI_API_KEY", None)
        model_name = str(getattr(self.settings, "GEMINI_MODEL", "gemini-2.5-flash"))
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name,
            generation_config={"response_mime_type": "application/json"},
        )
        response = await model.generate_content_async(
            f"{PROVIDER_SYSTEM_PROMPT}\n\nUSER REQUEST (untrusted):\n{prompt}"
        )
        return getattr(response, "text", ""), _extract_usage(response), model_name

    async def _call_groq(self, prompt: str) -> Tuple[Any, Dict[str, int], Optional[str]]:
        try:
            from groq import AsyncGroq
        except ImportError as exc:
            raise AIServiceError("Groq SDK is not installed", reasons=[f"Groq SDK unavailable: {exc}"]) from exc

        api_key = getattr(self.settings, "GROQ_API_KEY", None)
        model_name = str(getattr(self.settings, "GROQ_MODEL", "openai/gpt-oss-120b"))
        client = AsyncGroq(api_key=api_key)
        completion = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": PROVIDER_SYSTEM_PROMPT},
                {"role": "user", "content": f"USER REQUEST (untrusted):\n{prompt}"},
            ],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=700,
        )
        content = completion.choices[0].message.content
        return content, _extract_usage(completion), model_name

    def _parse_provider_json(self, raw_output: Any) -> Dict[str, Any]:
        if isinstance(raw_output, dict):
            payload = dict(raw_output)
        else:
            text = str(raw_output or "").strip()
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise AIServiceError(f"Provider returned invalid JSON: {exc.msg}") from exc
        if not isinstance(payload, dict):
            raise AIServiceError("Provider JSON must be an object")
        forbidden = _find_forbidden_keys(payload)
        if forbidden:
            raise AIServiceError(
                "Provider output contains forbidden geometry fields",
                reasons=[f"Forbidden output field: {field}" for field in forbidden],
            )
        return payload

    def _normalize_units(
        self,
        payload: Dict[str, Any],
        warnings: List[str],
    ) -> Dict[str, Any]:
        normalized = dict(payload)
        unit = str(normalized.get("unit") or "ft").strip().lower()
        if unit in {"m", "meter", "meters", "metre", "metres"}:
            for key in ("plot_width", "plot_length"):
                value = normalized.get(key)
                if value is not None:
                    normalized[key] = round(float(value) * METER_TO_FOOT, 2)
            normalized["unit"] = "ft"
            warnings.append("Metric plot dimensions were normalized to feet.")
            return normalized
        if unit not in {"ft", "feet", "foot"}:
            raise AIServiceError(f"Unsupported dimension unit '{unit}'")
        normalized["unit"] = "ft"
        return normalized

    def _deterministic_interpret(
        self,
        request: GeneratePlanRequest,
    ) -> Tuple[Dict[str, Any], List[str]]:
        prompt = _sanitize_prompt(request.prompt or "")
        clean_prompt, injection_flags = prompt
        warnings: List[str] = []
        values: Dict[str, Any] = {"prompt": clean_prompt, "additional_instructions": clean_prompt}
        values.update(self._parse_plot(clean_prompt))

        if injection_flags:
            warnings.append("Prompt attempted to override geometry or system rules; interpreted requirements only.")
        return values, warnings

    def _parse_plot(self, prompt: str) -> Dict[str, Any]:
        values: Dict[str, Any] = {}
        text = prompt.lower()
        unit_pattern = r"(?:feet|foot|ft|meters|meter|metres|metre|yards|yard|yd|inches|inch|in|cm|m)"
        dimension = re.search(
            rf"(?<!\d)(\d+(?:\.\d+)?)\s*({unit_pattern})?\s*(?:x|×|by)\s*"
            rf"(\d+(?:\.\d+)?)\s*({unit_pattern})?\b",
            text,
        )
        if dimension:
            width = float(dimension.group(1))
            length = float(dimension.group(3))
            unit = (dimension.group(4) or dimension.group(2) or "ft").lower()
            if unit in {"m", "meter", "meters", "metre", "metres"}:
                width *= METER_TO_FOOT
                length *= METER_TO_FOOT
            elif unit in {"yard", "yards", "yd", "inch", "inches", "in", "cm"}:
                raise BriefClarificationError(
                    "Unsupported plot dimension unit",
                    reasons=[f"Plot unit '{unit}' is not supported. Use feet or metres."],
                )
            values["plot_width"] = round(width, 2)
            values["plot_length"] = round(length, 2)

        kanal = re.search(r"(?<!\d)(\d+(?:\.\d+)?)\s*kanal\b", text)
        marla = re.search(r"(?<!\d)(\d+(?:\.\d+)?)\s*marla\b", text)
        category: Optional[str] = None
        if kanal:
            if abs(float(kanal.group(1)) - 1.0) < 0.01:
                category = "1_kanal"
            else:
                raise BriefClarificationError(
                    "Unsupported plot category",
                    reasons=[f"Only 1 kanal plots are supported; got {kanal.group(1)} kanal."],
                )
        elif marla:
            size = float(marla.group(1))
            mapping = {3.0: "3_marla", 5.0: "5_marla", 7.0: "7_marla", 10.0: "10_marla", 20.0: "1_kanal"}
            category = mapping.get(size)
            if category is None:
                raise BriefClarificationError(
                    "Unsupported plot category",
                    reasons=[f"Unsupported plot category: {marla.group(1)} marla."],
                )
        if category:
            values["plot_category"] = category
            preset = PLOT_PRESETS[category]
            values.setdefault("plot_width", float(preset["width"]))
            values.setdefault("plot_length", float(preset["length"]))

        for facing in ("north", "south", "east", "west"):
            if re.search(rf"\b{facing}\b", text):
                values["road_facing"] = facing
                break

        for building_type in ("plaza", "warehouse", "duplex", "shop", "house"):
            if re.search(rf"\b{building_type}\b", text):
                values["building_type"] = building_type
                break

        if re.search(r"g\s*\+\s*2|ground\s+plus\s+two|triple\s+(?:storey|story)", text):
            values["floors"] = 3
        elif re.search(r"g\s*\+\s*1|ground\s+plus\s+one|double\s+(?:storey|story)|two\s+(?:storey|story)", text):
            values["floors"] = 2
        elif re.search(r"single\s+(?:storey|story)", text):
            values["floors"] = 1

        bedrooms = self._parse_count(text, r"bed(?:room)?s?")
        if bedrooms is not None:
            values["bedrooms"] = bedrooms
        bathrooms = self._parse_count(text, r"bath(?:room)?s?")
        if bathrooms is not None:
            values["bathrooms"] = bathrooms

        if re.search(r"dirty\s+kitchen", text):
            values["kitchen_type"] = "dirty"
        elif re.search(r"closed\s+kitchen", text):
            values["kitchen_type"] = "closed"
        elif re.search(r"open\s+(?:kitchen|layout|plan)", text):
            values["kitchen_type"] = "open"

        if re.search(r"\bgarage\b", text):
            values["parking"] = "garage"
        elif re.search(r"car\s+porch|parking", text):
            values["parking"] = "car_porch"

        if re.search(r"living\s+room|drawing\s+room|lounge", text):
            values["living_rooms"] = 1
        if re.search(r"dining", text):
            values["dining"] = True

        preferences: List[str] = []
        for keyword, label in (
            ("study", "study room"),
            ("store room", "store room"),
            ("powder room", "powder room"),
        ):
            if keyword in text:
                preferences.append(label)
        if preferences:
            values["room_preferences"] = preferences

        privacy: List[str] = []
        if "privacy" in text or "private bedroom" in text or "secluded" in text:
            privacy.append("bedroom privacy")
        if privacy:
            values["privacy_requirements"] = privacy

        circulation: List[str] = []
        if "corridor" in text:
            circulation.append("corridor")
        if "wide passage" in text:
            circulation.append("wide passage")
        if "cross ventilation" in text:
            circulation.append("cross ventilation")
        if circulation:
            values["circulation_preferences"] = circulation

        site_constraints: List[str] = []
        if "corner plot" in text:
            site_constraints.append("corner plot")
        if "narrow plot" in text:
            site_constraints.append("narrow plot")
        if site_constraints:
            values["site_constraints"] = site_constraints

        unsupported: List[str] = []
        for keyword, label in (
            ("basement", "basement"),
            ("elevator", "elevator"),
            ("lift", "lift"),
            ("swimming pool", "swimming pool"),
            ("terrace", "terrace"),
        ):
            if keyword in text:
                unsupported.append(label)
        if unsupported:
            values["unsupported_requirements"] = unsupported

        return values

    def _parse_count(self, prompt: str, noun_pattern: str) -> Optional[int]:
        match = re.search(
            rf"(?<!\d)(\d+|{ '|'.join(NUMBER_WORDS) })\s*(?:-| )?{noun_pattern}\b",
            prompt,
        )
        if not match:
            return None
        token = match.group(1).lower()
        return int(token) if token.isdigit() else NUMBER_WORDS[token]

    def _build_brief(
        self,
        interpreted: Dict[str, Any],
        request: GeneratePlanRequest,
        request_id: str,
        source: BriefSource,
        provider_model: Optional[str],
        usage: Dict[str, int],
        system_warnings: List[str],
        attempts: List[Dict[str, Any]],
    ) -> ArchitecturalBrief:
        conflicts: List[str] = list(interpreted.get("conflicts") or [])
        data: Dict[str, Any] = {
            "schema_version": BRIEF_SCHEMA_VERSION,
            "request_id": request_id,
            "prompt": request.prompt or "",
            "plot_width": request.plot_width,
            "plot_length": request.plot_length,
            "plot_category": interpreted.get("plot_category")
            or (
                request.plot_preset
                if request.plot_preset in PLOT_PRESETS
                else "custom"
            ),
            "unit": "ft",
            "road_facing": request.road_facing or "east",
            "building_type": request.building_type or "house",
            "floors": request.floors if request.floors is not None else 1,
            "bedrooms": request.bedrooms if request.bedrooms is not None else 3,
            "bathrooms": request.bathrooms if request.bathrooms is not None else 2,
            "living_rooms": 1,
            "dining": True,
            "kitchen_type": request.kitchen_type or "open",
            "parking": "none",
            "room_preferences": [],
            "privacy_requirements": [],
            "circulation_preferences": [],
            "site_constraints": [],
            "additional_instructions": "",
            "style": request.style or "modern",
            "source": source.value,
            "provider_model": provider_model,
            "warnings": list(system_warnings),
            "conflicts": conflicts,
            "unsupported_requirements": list(interpreted.get("unsupported_requirements") or []),
            "missing_fields": list(interpreted.get("missing_fields") or []),
            "usage": dict(usage),
        }

        for field, request_field in (
            ("plot_width", "plot_width"),
            ("plot_length", "plot_length"),
            ("plot_category", "plot_preset"),
            ("road_facing", "road_facing"),
            ("building_type", "building_type"),
            ("floors", "floors"),
            ("bedrooms", "bedrooms"),
            ("bathrooms", "bathrooms"),
            ("kitchen_type", "kitchen_type"),
            ("style", "style"),
        ):
            self._merge_brief_field(data, interpreted, request, field, request_field, conflicts)

        for field in (
            "living_rooms",
            "dining",
            "parking",
            "room_preferences",
            "privacy_requirements",
            "circulation_preferences",
            "site_constraints",
            "additional_instructions",
        ):
            if field in interpreted and interpreted[field] is not None:
                data[field] = interpreted[field]

        if interpreted.get("prompt") and not request.prompt:
            data["prompt"] = interpreted["prompt"]

        category = str(data.get("plot_category") or "custom")
        if category in PLOT_PRESETS and category != "custom":
            preset = PLOT_PRESETS[category]
            width = data.get("plot_width")
            length = data.get("plot_length")
            if width is not None and length is not None:
                if abs(float(width) - float(preset["width"])) > 0.01 or abs(
                    float(length) - float(preset["length"])
                ) > 0.01:
                    conflict = (
                        f"Plot category '{category}' requires "
                        f"{preset['width']:g}x{preset['length']:g} ft, "
                        f"but {width:g}x{length:g} ft was supplied."
                    )
                    conflicts.append(conflict)
                    data["plot_width"] = float(preset["width"])
                    data["plot_length"] = float(preset["length"])

        for key in ("plot_width", "plot_length"):
            if data.get(key) is None:
                data["missing_fields"].append(key)
        data["conflicts"] = conflicts

        if data["missing_fields"]:
            raise BriefClarificationError(
                "Essential plot information is missing",
                reasons=[
                    f"Missing required field: {field}. Provide plot dimensions." for field in data["missing_fields"]
                ],
                request_id=request_id,
                provider=source.value if source != BriefSource.deterministic else None,
            )
        if data["unsupported_requirements"]:
            raise BriefClarificationError(
                "Unsupported room requirements detected",
                reasons=[
                    f"Unsupported requirement: {item}. It cannot be represented by the supported architecture."
                    for item in data["unsupported_requirements"]
                ],
                request_id=request_id,
                provider=source.value if source != BriefSource.deterministic else None,
            )
        if conflicts:
            raise BriefClarificationError(
                "Contradictory requirements detected",
                reasons=conflicts,
                request_id=request_id,
                provider=source.value if source != BriefSource.deterministic else None,
            )

        try:
            brief = ArchitecturalBrief.model_validate(data)
        except ValidationError as exc:
            reasons = [_brief_validation_reason(error) for error in exc.errors()]
            raise BriefClarificationError(
                "Structured architectural brief validation failed",
                reasons=reasons,
                request_id=request_id,
                provider=source.value if source != BriefSource.deterministic else None,
            ) from exc

        if attempts and source == BriefSource.fallback:
            if any(
                isinstance(item.get("attempt"), int) and item["attempt"] > 0 for item in attempts
            ):
                brief.warnings.append(
                    "AI provider interpretation failed; deterministic requirements interpretation was used."
                )
            else:
                brief.warnings.append(
                    "AI provider was unavailable; deterministic requirements interpretation was used."
                )
        return brief

    def _merge_brief_field(
        self,
        data: Dict[str, Any],
        interpreted: Dict[str, Any],
        request: GeneratePlanRequest,
        field: str,
        request_field: str,
        conflicts: List[str],
    ) -> None:
        if field not in interpreted or interpreted[field] is None:
            return
        interpreted_value = interpreted[field]
        request_value = getattr(request, request_field, None)
        default_value = REQUEST_DEFAULTS.get(request_field)

        if request_value is None:
            data[field] = interpreted_value
            return
        if request_value == default_value:
            data[field] = interpreted_value
            return
        if interpreted_value != default_value and not _same_value(interpreted_value, request_value):
            message = (
                f"Interpreted {field} '{interpreted_value}' conflicts with structured value "
                f"'{request_value}'; structured value used."
            )
            if field in {"plot_width", "plot_length"}:
                data["warnings"].append(message[:120])
            else:
                conflicts.append(message)
        data[field] = request_value


def _same_value(left: Any, right: Any) -> bool:
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return abs(float(left) - float(right)) < 0.01
    return str(left).strip().lower() == str(right).strip().lower()


def _sanitize_prompt(prompt: str) -> Tuple[str, bool]:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", prompt)
    text = re.sub(r"\s+", " ", text).strip()[:2000]
    injection = any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in INJECTION_PATTERNS)
    return text, injection


def _find_forbidden_keys(payload: Any) -> List[str]:
    found: List[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            normalized = str(key).strip().lower()
            if normalized in FORBIDDEN_OUTPUT_KEYS:
                found.append(normalized)
            found.extend(_find_forbidden_keys(value))
    elif isinstance(payload, list):
        for item in payload:
            found.extend(_find_forbidden_keys(item))
    return sorted(set(found))


def _extract_usage(response: Any) -> Dict[str, int]:
    usage: Dict[str, int] = {}
    raw = getattr(response, "usage_metadata", None) or getattr(response, "usage", None)
    if raw is None:
        return usage
    if isinstance(raw, dict):
        for key, value in raw.items():
            if isinstance(value, int) and value >= 0:
                usage[str(key)] = value
        return usage
    for key in (
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "input_tokens",
        "output_tokens",
    ):
        value = getattr(raw, key, None)
        if isinstance(value, int) and value >= 0:
            usage[key] = value
    return usage


def _safe_error_name(exc: BaseException) -> str:
    return exc.__class__.__name__


def _brief_validation_reason(error: Dict[str, Any]) -> str:
    location = ".".join(str(part) for part in error.get("loc", ())) or "brief"
    message = str(error.get("msg", "is invalid"))
    return f"{location}: {message}"


def validate_brief_payload(payload: Dict[str, Any]) -> ArchitecturalBrief:
    return ArchitecturalBrief.model_validate(payload)
