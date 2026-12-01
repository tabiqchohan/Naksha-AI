export const CBM_SCHEMA_VERSION = '1.1.0';
export const SUPPORTED_CBM_VERSIONS = ['1.0.0', '1.1.0'];
export const GRID_STEP = 1;
export const HISTORY_LIMIT = 60;

const EPS = 0.001;
const DEFAULT_WALL_THICKNESS = 0.75;
const DEFAULT_WALL_HEIGHT = 11;
const MIN_ROOM_DIMENSION = 2;

export function clone(value) {
  return value == null ? value : JSON.parse(JSON.stringify(value));
}

function round(value, digits = 2) {
  const factor = 10 ** digits;
  return Math.round(Number(value) * factor) / factor;
}

function stableId(prefix, parts) {
  const text = `${prefix}:${parts.map((part) => (Array.isArray(part) ? part.join(',') : String(part))).join('|')}`;
  let hash = 2166136261;
  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return `${prefix}_${(hash >>> 0).toString(16).padStart(8, '0')}`;
}

function collectIds(cbm) {
  const values = [];
  const scopes = ['levels', 'walls', 'rooms', 'openings', 'slabs', 'ceilings', 'stairs', 'materials'];
  for (const scope of scopes) {
    for (const item of cbm?.[scope] || []) values.push(item.id || item.material_id);
  }
  if (cbm?.roof?.id) values.push(cbm.roof.id);
  return values;
}

export function nextId(cbm, prefix) {
  const used = new Set(collectIds(cbm).filter(Boolean));
  let counter = 1;
  while (used.has(`${prefix}_${counter}`)) counter += 1;
  return `${prefix}_${counter}`;
}

export function polygonBounds(polygon) {
  if (!Array.isArray(polygon) || polygon.length === 0) return null;
  const xs = polygon.map((point) => Number(point[0]));
  const ys = polygon.map((point) => Number(point[1]));
  if (xs.some((value) => !Number.isFinite(value)) || ys.some((value) => !Number.isFinite(value))) return null;
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  return { minX, minY, maxX, maxY, width: maxX - minX, length: maxY - minY };
}

export function polygonArea(polygon) {
  const bounds = polygonBounds(polygon);
  if (!bounds) return 0;
  let total = 0;
  for (let index = 0; index < polygon.length; index += 1) {
    const [x1, y1] = polygon[index];
    const [x2, y2] = polygon[(index + 1) % polygon.length];
    total += x1 * y2 - x2 * y1;
  }
  return Math.abs(total) / 2;
}

function orientation(value) {
  return Math.sign(Math.abs(value) < EPS ? 0 : value);
}

function segmentsCross(a, b, c, d) {
  const o1 = orientation((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
  const o2 = orientation((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]));
  const o3 = orientation((d[0] - c[0]) * (a[1] - c[1]) - (d[1] - c[1]) * (a[0] - c[0]));
  const o4 = orientation((d[0] - c[0]) * (b[1] - c[1]) - (d[1] - c[1]) * (b[0] - c[0]));
  return o1 !== o2 && o3 !== o4 && o1 !== 0 && o2 !== 0 && o3 !== 0 && o4 !== 0;
}

export function validatePolygonGeometry(polygon) {
  if (!Array.isArray(polygon) || polygon.length < 3) {
    return { valid: false, message: 'Polygon must have at least 3 vertices.' };
  }
  const points = polygon.map((point) => [Number(point[0]), Number(point[1])]);
  if (points.some((point) => point.some((value) => !Number.isFinite(value)))) {
    return { valid: false, message: 'Polygon contains non-finite coordinates.' };
  }
  for (let index = 0; index < points.length; index += 1) {
    const next = points[(index + 1) % points.length];
    if (Math.hypot(points[index][0] - next[0], points[index][1] - next[1]) < EPS) {
      return { valid: false, message: 'Polygon contains duplicate consecutive vertices.' };
    }
  }
  const area = polygonArea(points);
  if (area <= EPS) return { valid: false, message: 'Polygon area is zero or near-zero.' };
  for (let first = 0; first < points.length; first += 1) {
    for (let second = first + 2; second < points.length; second += 1) {
      if (first === 0 && second === points.length - 1) continue;
      if (segmentsCross(points[first], points[(first + 1) % points.length], points[second], points[(second + 1) % points.length])) {
        return { valid: false, message: 'Polygon is self-intersecting.' };
      }
    }
  }
  return { valid: true, message: '', area: round(area) };
}

export function buildableBounds(cbm) {
  const width = Number(cbm?.site?.plot_width) || 0;
  const length = Number(cbm?.site?.plot_length) || 0;
  const setbacks = cbm?.site?.setbacks || {};
  const front = Number(setbacks.front) || 0;
  const rear = Number(setbacks.rear) || 0;
  const left = Number(setbacks.left) || 0;
  const right = Number(setbacks.right) || 0;
  const bounds = { minX: left, minY: front, maxX: width - right, maxY: length - rear };
  if (bounds.maxX <= bounds.minX || bounds.maxY <= bounds.minY) {
    return { minX: 0, minY: 0, maxX: width, maxY: length };
  }
  return bounds;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function clampBounds(bounds, cbm, minWidth = MIN_ROOM_DIMENSION, minLength = MIN_ROOM_DIMENSION) {
  const limit = buildableBounds(cbm);
  const width = clamp(Number(bounds.width), minWidth, limit.maxX - limit.minX);
  const length = clamp(Number(bounds.length), minLength, limit.maxY - limit.minY);
  const minX = clamp(Number(bounds.minX), limit.minX, limit.maxX - width);
  const minY = clamp(Number(bounds.minY), limit.minY, limit.maxY - length);
  return { minX: round(minX, 3), minY: round(minY, 3), maxX: round(minX + width, 3), maxY: round(minY + length, 3), width: round(width, 3), length: round(length, 3) };
}

export function setRoomFromBounds(room, bounds) {
  const next = { ...room };
  const minX = Number(bounds.minX);
  const minY = Number(bounds.minY);
  const maxX = Number(bounds.maxX ?? minX + Number(bounds.width));
  const maxY = Number(bounds.maxY ?? minY + Number(bounds.length));
  const width = maxX - minX;
  const length = maxY - minY;
  const area = round(width * length);
  next.polygon = [
    [round(minX, 3), round(minY, 3)],
    [round(maxX, 3), round(minY, 3)],
    [round(maxX, 3), round(maxY, 3)],
    [round(minX, 3), round(maxY, 3)],
  ];
  next.area_sqft = area;
  next.dimensions = { ...(next.dimensions || {}), width: round(width), length: round(length) };
  return next;
}

export function levelRooms(cbm, levelId) {
  return (cbm?.rooms || []).filter((room) => room.level_id === levelId);
}

export function levelWalls(cbm, levelId) {
  return (cbm?.walls || []).filter((wall) => wall.level_id === levelId);
}

export function levelOpenings(cbm, levelId) {
  return (cbm?.openings || []).filter((opening) => opening.level_id === levelId);
}

export function sortedLevels(cbm) {
  return [...(cbm?.levels || [])].sort((first, second) => Number(first.index) - Number(second.index));
}

export function defaultLevelId(cbm, index = 0) {
  const levels = sortedLevels(cbm);
  return levels[index]?.level_id || levels[0]?.level_id || null;
}

function segmentInfo(segment) {
  if (!Array.isArray(segment) || segment.length < 2) return null;
  const [first, second] = segment;
  const x1 = Number(first[0]);
  const y1 = Number(first[1]);
  const x2 = Number(second[0]);
  const y2 = Number(second[1]);
  if (![x1, y1, x2, y2].every(Number.isFinite)) return null;
  if (Math.abs(y2 - y1) <= EPS && Math.abs(x2 - x1) > EPS) {
    return { orientation: 'horizontal', line: round(y1, 3), start: round(Math.min(x1, x2), 3), end: round(Math.max(x1, x2), 3) };
  }
  if (Math.abs(x2 - x1) <= EPS && Math.abs(y2 - y1) > EPS) {
    return { orientation: 'vertical', line: round(x1, 3), start: round(Math.min(y1, y2), 3), end: round(Math.max(y1, y2), 3) };
  }
  return null;
}

function wallInfo(wall) {
  return segmentInfo([wall.start, wall.end]);
}

export function wallGeometryInfo(wall) {
  return wallInfo(wall);
}

function pointAt(info, coordinate) {
  return info.orientation === 'horizontal' ? [coordinate, info.line] : [info.line, coordinate];
}

function covers(info, coordinate) {
  return coordinate >= info.start - EPS && coordinate <= info.end + EPS;
}

function overlapLength(first, second) {
  return Math.min(first.end, second.end) - Math.max(first.start, second.start);
}

function bestOldWall(info, oldWalls) {
  let best = null;
  let bestOverlap = 0;
  for (const wall of oldWalls) {
    const oldInfo = wallInfo(wall);
    if (!oldInfo || oldInfo.orientation !== info.orientation || Math.abs(oldInfo.line - info.line) > EPS) continue;
    const overlap = overlapLength(info, oldInfo);
    if (overlap > bestOverlap + EPS) {
      best = wall;
      bestOverlap = overlap;
    }
  }
  return best ? { wall: best, overlap: bestOverlap } : null;
}

function siteBoundarySegments(cbm) {
  const boundary = cbm?.site?.boundary;
  if (!Array.isArray(boundary) || boundary.length < 3) {
    const width = Number(cbm?.site?.plot_width) || 0;
    const length = Number(cbm?.site?.plot_length) || 0;
    return [
      [[0, 0], [width, 0]],
      [[width, 0], [width, length]],
      [[width, length], [0, length]],
      [[0, length], [0, 0]],
    ];
  }
  return boundary.map((point, index) => [point, boundary[(index + 1) % boundary.length]]);
}

export function canonicalizeWalls(cbm, levelId) {
  const raw = [];
  for (const room of levelRooms(cbm, levelId)) {
    const polygon = room.polygon || [];
    for (let index = 0; index < polygon.length; index += 1) {
      const info = segmentInfo([polygon[index], polygon[(index + 1) % polygon.length]]);
      if (info) raw.push({ ...info, roomId: room.id, boundary: false });
    }
  }
  for (const segment of siteBoundarySegments(cbm)) {
    const info = segmentInfo(segment);
    if (info) raw.push({ ...info, roomId: null, boundary: true });
  }

  const groups = new Map();
  for (const item of raw) {
    const key = `${item.orientation}:${item.line}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(item);
  }

  const oldWalls = levelWalls(cbm, levelId);
  const usedOldIds = new Set();
  const walls = [];
  for (const [key, items] of groups.entries()) {
    const [orientationName, lineText] = key.split(':');
    const line = Number(lineText);
    const breaks = [...new Set(items.flatMap((item) => [item.start, item.end]))].sort((first, second) => first - second);
    let merged = null;
    const flush = () => {
      if (!merged) return;
      const info = { orientation: orientationName, line, start: merged.start, end: merged.end };
      const roomIds = [...new Set(merged.rooms)].sort();
      const isBoundary = merged.boundary;
      const matching = bestOldWall(info, oldWalls);
      const exact = matching && !usedOldIds.has(matching.wall.id) && matching.overlap >= info.end - info.start - EPS;
      const id = exact ? matching.wall.id : stableId('wall', [cbm.project_id, levelId, orientationName, line, info.start, info.end]);
      if (exact) usedOldIds.add(id);
      const level = (cbm.levels || []).find((candidate) => candidate.level_id === levelId);
      const height = matching?.wall?.height || Number(level?.height) || DEFAULT_WALL_HEIGHT;
      const thickness = matching?.wall?.thickness || DEFAULT_WALL_THICKNESS;
      const shared = roomIds.length > 1;
      walls.push({
        id,
        level_id: levelId,
        start: pointAt(info, info.start),
        end: pointAt(info, info.end),
        thickness,
        height,
        wall_type: roomIds.length === 0 ? 'boundary' : isBoundary ? 'exterior' : shared ? 'interior' : 'interior',
        material: matching?.wall?.material || 'brick_masonry',
        material_id: matching?.wall?.material_id || null,
        owner_room_id: roomIds[0] || null,
        shared_with_room_ids: roomIds.slice(1),
        shared_wall_id: shared ? id : null,
        is_shared: shared,
        metadata: matching?.wall?.metadata || {},
      });
      merged = null;
    };
    for (let index = 0; index < breaks.length - 1; index += 1) {
      const start = breaks[index];
      const end = breaks[index + 1];
      if (end - start <= EPS) continue;
      const midpoint = (start + end) / 2;
      const covering = items.filter((item) => covers(item, midpoint));
      if (covering.length === 0) {
        flush();
        continue;
      }
      if (merged && Math.abs(merged.end - start) <= EPS) {
        merged.end = end;
        for (const item of covering) {
          if (item.roomId) merged.rooms.push(item.roomId);
          if (item.boundary) merged.boundary = true;
        }
      } else {
        flush();
        merged = { start, end, rooms: [], boundary: false };
        for (const item of covering) {
          if (item.roomId) merged.rooms.push(item.roomId);
          if (item.boundary) merged.boundary = true;
        }
      }
    }
    flush();
  }
  return walls.sort((first, second) => String(first.id).localeCompare(String(second.id)));
}

function remapOpenings(cbm, oldWalls, newWalls, levelId) {
  const dropped = [];
  const remapped = [];
  for (const opening of levelOpenings(cbm, levelId)) {
    const oldWall = oldWalls.find((wall) => wall.id === opening.wall_id);
    const oldInfo = oldWall ? wallInfo(oldWall) : null;
    if (!oldInfo) {
      dropped.push(opening.id);
      continue;
    }
    const absoluteStart = oldInfo.start + Number(opening.offset_from_start);
    const absoluteEnd = absoluteStart + Number(opening.width);
    const candidates = newWalls
      .map((wall) => ({ wall, info: wallInfo(wall) }))
      .filter(({ info }) => info && info.orientation === oldInfo.orientation && Math.abs(info.line - oldInfo.line) <= EPS && covers(info, absoluteStart) && covers(info, absoluteEnd));
    if (candidates.length === 0) {
      dropped.push(opening.id);
      continue;
    }
    const chosen = candidates.sort((first, second) => (second.info.end - second.info.start) - (first.info.end - first.info.start))[0];
    remapped.push({
      ...opening,
      wall_id: chosen.wall.id,
      level_id: levelId,
      offset_from_start: round(absoluteStart - chosen.info.start, 3),
    });
  }
  return { openings: remapped, dropped };
}

export function rebuildLevelGeometry(cbm, levelId) {
  const next = clone(cbm);
  const oldWalls = levelWalls(next, levelId);
  const walls = canonicalizeWalls(next, levelId);
  next.walls = [...next.walls.filter((wall) => wall.level_id !== levelId), ...walls];
  const { openings, dropped } = remapOpenings(next, oldWalls, walls, levelId);
  next.openings = [...next.openings.filter((opening) => opening.level_id !== levelId), ...openings];
  return {
    cbm: next,
    warnings: dropped.map((id) => `Opening '${id}' was removed because its host wall no longer exists.`),
  };
}

function hasDuplicate(values) {
  const seen = new Set();
  for (const value of values) {
    if (!value) continue;
    if (seen.has(value)) return true;
    seen.add(value);
  }
  return false;
}

export function validateCbmDraft(cbm) {
  const errors = [];
  if (!cbm || typeof cbm !== 'object') return { is_valid: false, errors: ['CBM payload is missing.'], warnings: [] };
  if (!SUPPORTED_CBM_VERSIONS.includes(cbm.schema_version)) errors.push(`Unsupported CBM schema version '${cbm.schema_version}'.`);
  if (!cbm.site || Number(cbm.site.plot_width) <= 0 || Number(cbm.site.plot_length) <= 0) errors.push('CBM site must have positive plot dimensions.');
  if (hasDuplicate(collectIds(cbm))) errors.push('CBM contains duplicate stable identifiers.');

  const levelIds = new Set((cbm.levels || []).map((level) => level.level_id));
  for (const level of cbm.levels || []) {
    if (Number(level.elevation) < 0) errors.push(`Level '${level.level_id}' has a negative elevation.`);
  }

  const bounds = buildableBounds(cbm);
  for (const room of cbm.rooms || []) {
    if (!levelIds.has(room.level_id)) errors.push(`Room '${room.name}' has invalid level ownership '${room.level_id}'.`);
    const geometry = validatePolygonGeometry(room.polygon);
    if (!geometry.valid) errors.push(`Room '${room.name}' has invalid polygon: ${geometry.message}`);
    const roomBounds = polygonBounds(room.polygon);
    if (roomBounds) {
      if (roomBounds.width <= EPS || roomBounds.length <= EPS) errors.push(`Room '${room.name}' has a non-positive dimension.`);
      if (roomBounds.minX < bounds.minX - EPS || roomBounds.minY < bounds.minY - EPS || roomBounds.maxX > bounds.maxX + EPS || roomBounds.maxY > bounds.maxY + EPS) {
        errors.push(`Room '${room.name}' is outside the permitted buildable footprint.`);
      }
    }
  }

  for (let first = 0; first < (cbm.rooms || []).length; first += 1) {
    for (let second = first + 1; second < (cbm.rooms || []).length; second += 1) {
      const left = cbm.rooms[first];
      const right = cbm.rooms[second];
      if (left.level_id !== right.level_id) continue;
      const firstBounds = polygonBounds(left.polygon);
      const secondBounds = polygonBounds(right.polygon);
      if (!firstBounds || !secondBounds) continue;
      const overlapWidth = Math.min(firstBounds.maxX, secondBounds.maxX) - Math.max(firstBounds.minX, secondBounds.minX);
      const overlapLength = Math.min(firstBounds.maxY, secondBounds.maxY) - Math.max(firstBounds.minY, secondBounds.minY);
      if (overlapWidth > EPS && overlapLength > EPS) errors.push(`Room overlap detected between '${left.name}' and '${right.name}'.`);
    }
  }

  const wallById = new Map();
  for (const wall of cbm.walls || []) {
    wallById.set(wall.id, wall);
    if (!levelIds.has(wall.level_id)) errors.push(`Wall '${wall.id}' has invalid level ownership '${wall.level_id}'.`);
    const info = wallInfo(wall);
    if (!info || info.end - info.start <= EPS) errors.push(`Wall '${wall.id}' has invalid or zero-length geometry.`);
  }

  for (const opening of cbm.openings || []) {
    if (!levelIds.has(opening.level_id)) errors.push(`Opening '${opening.id}' has invalid level ownership '${opening.level_id}'.`);
    const wall = wallById.get(opening.wall_id);
    if (!wall) {
      errors.push(`Opening '${opening.id}' is orphaned from its host wall.`);
      continue;
    }
    if (wall.level_id !== opening.level_id) errors.push(`Opening '${opening.id}' level does not match its host wall.`);
    const info = wallInfo(wall);
    if (!info) continue;
    if (Number(opening.width) <= 0) errors.push(`Opening '${opening.id}' has a non-positive width.`);
    if (Number(opening.offset_from_start) < 0) errors.push(`Opening '${opening.id}' has a negative offset.`);
    if (Number(opening.offset_from_start) + Number(opening.width) > info.end - info.start + EPS) errors.push(`Opening '${opening.id}' exceeds its host wall bounds.`);
  }

  for (const stair of cbm.stairs || []) {
    if (!levelIds.has(stair.level_id) || !levelIds.has(stair.target_level_id)) errors.push(`Stair '${stair.id}' has invalid level ownership.`);
    if (stair.level_id === stair.target_level_id) errors.push(`Stair '${stair.id}' must connect two distinct levels.`);
    for (const levelId of stair.connected_level_ids || []) {
      if (!levelIds.has(levelId)) errors.push(`Stair '${stair.id}' references unknown level '${levelId}'.`);
    }
  }

  return { is_valid: errors.length === 0, errors, warnings: [] };
}

export function snapCoordinate(value, gridSize = GRID_STEP) {
  const step = Number(gridSize) > 0 ? Number(gridSize) : GRID_STEP;
  return round(Math.round(Number(value) / step) * step, 3);
}

export function snapPointToModel(cbm, levelId, point, gridSize = GRID_STEP, threshold = 1.5) {
  const x = Number(point[0]);
  const y = Number(point[1]);
  let best = null;
  let bestDistance = threshold;
  for (const wall of levelWalls(cbm, levelId)) {
    for (const endpoint of [wall.start, wall.end]) {
      const distance = Math.hypot(Number(endpoint[0]) - x, Number(endpoint[1]) - y);
      if (distance < bestDistance) {
        bestDistance = distance;
        best = [Number(endpoint[0]), Number(endpoint[1])];
      }
    }
  }
  return best || [snapCoordinate(x, gridSize), snapCoordinate(y, gridSize)];
}

function clampDeltaForRooms(cbm, roomIds, boundsChange) {
  const limit = buildableBounds(cbm);
  let deltaX = boundsChange.deltaX || 0;
  let deltaY = boundsChange.deltaY || 0;
  for (const roomId of roomIds) {
    const room = (cbm.rooms || []).find((candidate) => candidate.id === roomId);
    if (!room) continue;
    const bounds = polygonBounds(room.polygon);
    if (!bounds) continue;
    deltaX = clamp(deltaX, limit.minX - bounds.minX, limit.maxX - bounds.maxX);
    deltaY = clamp(deltaY, limit.minY - bounds.minY, limit.maxY - bounds.maxY);
  }
  return { deltaX: round(deltaX, 3), deltaY: round(deltaY, 3) };
}

export function moveRoom(cbm, roomId, deltaX, deltaY) {
  const next = clone(cbm);
  const room = next.rooms.find((candidate) => candidate.id === roomId);
  if (!room) throw new Error(`Room '${roomId}' was not found.`);
  const bounds = polygonBounds(room.polygon);
  const delta = clampDeltaForRooms(next, [roomId], { deltaX, deltaY });
  const moved = setRoomFromBounds(room, {
    minX: bounds.minX + delta.deltaX,
    minY: bounds.minY + delta.deltaY,
    width: bounds.width,
    length: bounds.length,
  });
  next.rooms = next.rooms.map((candidate) => (candidate.id === roomId ? moved : candidate));
  return rebuildLevelGeometry(next, room.level_id);
}

export function resizeRoom(cbm, roomId, bounds) {
  const next = clone(cbm);
  const room = next.rooms.find((candidate) => candidate.id === roomId);
  if (!room) throw new Error(`Room '${roomId}' was not found.`);
  const resized = setRoomFromBounds(room, clampBounds(bounds, next));
  next.rooms = next.rooms.map((candidate) => (candidate.id === roomId ? resized : candidate));
  return rebuildLevelGeometry(next, room.level_id);
}

function findRoomPlacement(cbm, levelId, width, length) {
  const limit = buildableBounds(cbm);
  const step = 2;
  const rooms = levelRooms(cbm, levelId).map((room) => polygonBounds(room.polygon)).filter(Boolean);
  for (let y = limit.minY; y + length <= limit.maxY + EPS; y += step) {
    for (let x = limit.minX; x + width <= limit.maxX + EPS; x += step) {
      const candidate = { minX: x, minY: y, maxX: x + width, maxY: y + length };
      const overlaps = rooms.some((room) => {
        const overlapWidth = Math.min(candidate.maxX, room.maxX) - Math.max(candidate.minX, room.minX);
        const overlapLength = Math.min(candidate.maxY, room.maxY) - Math.max(candidate.minY, room.minY);
        return overlapWidth > EPS && overlapLength > EPS;
      });
      if (!overlaps) return candidate;
    }
  }
  throw new Error(`No free ${width} ft × ${length} ft space is available on this level.`);
}

export function createRoom(cbm, options = {}) {
  const next = clone(cbm);
  const levelId = options.levelId || defaultLevelId(next);
  if (!levelId) throw new Error('The CBM must contain at least one level.');
  const level = next.levels.find((candidate) => candidate.level_id === levelId);
  const width = round(options.width ?? 12, 3);
  const length = round(options.length ?? 12, 3);
  const bounds = options.bounds
    ? clampBounds({ ...polygonBounds(options.bounds.polygon || options.bounds) }, next)
    : clampBounds({ ...findRoomPlacement(next, levelId, width, length), width, length }, next);
  const roomId = nextId(next, 'room');
  const room = setRoomFromBounds(
    {
      id: roomId,
      level_id: levelId,
      name: options.name || 'New Room',
      room_type: options.roomType || options.type || 'generic',
      color: options.color || '#475569',
      ceiling_height: options.ceilingHeight || Number(level?.height) || DEFAULT_WALL_HEIGHT,
      furniture: [],
      metadata: { editor_created: true },
    },
    bounds,
  );
  next.rooms = [...next.rooms, room];
  const rebuilt = rebuildLevelGeometry(next, levelId);
  return { ...rebuilt, roomId };
}

export function deleteRoom(cbm, roomId) {
  const next = clone(cbm);
  const room = next.rooms.find((candidate) => candidate.id === roomId);
  if (!room) throw new Error(`Room '${roomId}' was not found.`);
  const bounds = polygonBounds(room.polygon);
  next.rooms = next.rooms.filter((candidate) => candidate.id !== roomId);
  next.stairs = (next.stairs || []).filter((stair) => {
    const points = [stair.start_point, stair.end_point];
    return !points.some((point) => point && point[0] >= bounds.minX - EPS && point[0] <= bounds.maxX + EPS && point[1] >= bounds.minY - EPS && point[1] <= bounds.maxY + EPS);
  });
  const rebuilt = rebuildLevelGeometry(next, room.level_id);
  return { ...rebuilt, removedStairCount: (cbm.stairs || []).length - next.stairs.length };
}

export function updateRoom(cbm, roomId, patch = {}) {
  const next = clone(cbm);
  const room = next.rooms.find((candidate) => candidate.id === roomId);
  if (!room) throw new Error(`Room '${roomId}' was not found.`);
  let updated = { ...room };
  if (patch.name !== undefined) updated.name = String(patch.name).trim() || updated.name;
  if (patch.roomType !== undefined || patch.type !== undefined) updated.room_type = String(patch.roomType ?? patch.type);
  if (patch.color !== undefined) updated.color = String(patch.color);
  if (patch.width !== undefined || patch.length !== undefined) {
    const bounds = polygonBounds(updated.polygon);
    updated = setRoomFromBounds(updated, clampBounds({
      minX: bounds.minX,
      minY: bounds.minY,
      width: Number(patch.width ?? bounds.width),
      length: Number(patch.length ?? bounds.length),
    }, next));
  }
  next.rooms = next.rooms.map((candidate) => (candidate.id === roomId ? updated : candidate));
  return rebuildLevelGeometry(next, updated.level_id);
}

export function wallLength(wall) {
  const info = wallInfo(wall);
  return info ? round(info.end - info.start, 3) : 0;
}

function openingDefaults(openingType, wall) {
  const type = openingType === 'window' || openingType === 'ventilator' ? openingType : 'door';
  if (type === 'door') return { width: Math.min(3.5, Math.max(1.5, wallLength(wall) - 1)), height: 7, sill_height: 0, swing: 'inward_left' };
  return { width: Math.min(4, Math.max(1.5, wallLength(wall) - 1)), height: 4, sill_height: 3, swing: 'sliding' };
}

export function createOpening(cbm, options = {}) {
  const next = clone(cbm);
  const levelId = options.levelId || (options.wallId && (next.walls || []).find((wall) => wall.id === options.wallId)?.level_id) || defaultLevelId(next);
  const wall = options.wallId
    ? next.walls.find((candidate) => candidate.id === options.wallId)
    : levelWalls(next, levelId).find((candidate) => candidate.wall_type !== 'boundary');
  if (!wall) throw new Error('A host wall is required before adding an opening.');
  if (wall.level_id !== levelId) throw new Error('The selected host wall belongs to another level.');
  const defaults = openingDefaults(options.openingType || 'door', wall);
  const info = wallInfo(wall);
  const width = round(options.width ?? defaults.width, 3);
  const rawOffset = options.offset ?? Math.max(0, (info.end - info.start - width) / 2);
  const offset = round(clamp(rawOffset, 0, info.end - info.start - width), 3);
  const openingId = nextId(next, 'opening');
  const ownerRoom = (next.rooms || []).find((room) => room.id === wall.owner_room_id);
  next.openings = [
    ...next.openings,
    {
      id: openingId,
      wall_id: wall.id,
      level_id: wall.level_id,
      opening_type: defaults.type,
      offset_from_start: offset,
      width,
      height: round(options.height ?? defaults.height, 3),
      sill_height: round(options.sill_height ?? defaults.sill_height, 3),
      swing: options.swing ?? defaults.swing,
      metadata: { editor_created: true, legacy: { room_name: ownerRoom?.name || '' } },
    },
  ];
  return { cbm: next, openingId };
}

export function updateOpening(cbm, openingId, patch = {}) {
  const next = clone(cbm);
  const opening = next.openings.find((candidate) => candidate.id === openingId);
  if (!opening) throw new Error(`Opening '${openingId}' was not found.`);
  const wall = next.walls.find((candidate) => candidate.id === opening.wall_id);
  if (!wall) throw new Error(`Opening '${openingId}' has no host wall.`);
  const info = wallInfo(wall);
  const updated = { ...opening };
  if (patch.openingType !== undefined) updated.opening_type = patch.openingType;
  if (patch.swing !== undefined) updated.swing = patch.swing;
  if (patch.height !== undefined) updated.height = round(patch.height, 3);
  if (patch.sill_height !== undefined) updated.sill_height = round(patch.sill_height, 3);
  if (patch.width !== undefined) updated.width = round(patch.width, 3);
  if (patch.offset !== undefined || patch.offset_from_start !== undefined) {
    updated.offset_from_start = round(Number(patch.offset ?? patch.offset_from_start), 3);
  }
  updated.offset_from_start = round(clamp(updated.offset_from_start, 0, info.end - info.start - updated.width), 3);
  next.openings = next.openings.map((candidate) => (candidate.id === openingId ? updated : candidate));
  return { cbm: next };
}

export function deleteOpening(cbm, openingId) {
  const next = clone(cbm);
  next.openings = next.openings.filter((opening) => opening.id !== openingId);
  return { cbm: next };
}

export function updateWall(cbm, wallId, patch = {}) {
  const next = clone(cbm);
  const wall = next.walls.find((candidate) => candidate.id === wallId);
  if (!wall) throw new Error(`Wall '${wallId}' was not found.`);
  const updated = { ...wall };
  if (patch.thickness !== undefined) updated.thickness = round(Math.max(0.25, Number(patch.thickness)), 3);
  if (patch.height !== undefined) updated.height = round(Math.max(1, Number(patch.height)), 3);
  if (patch.wallType !== undefined) updated.wall_type = patch.wallType;
  if (patch.material !== undefined) updated.material = String(patch.material);
  next.walls = next.walls.map((candidate) => (candidate.id === wallId ? updated : candidate));
  return { cbm: next };
}

function roomIdsForWall(cbm, wall) {
  const ids = new Set([wall.owner_room_id, ...(wall.shared_with_room_ids || [])].filter(Boolean));
  if (ids.size === 0) {
    const info = wallInfo(wall);
    for (const room of levelRooms(cbm, wall.level_id)) {
      const bounds = polygonBounds(room.polygon);
      if (!bounds || !info) continue;
      const line = info.orientation === 'vertical' ? bounds.minX : bounds.minY;
      const opposite = info.orientation === 'vertical' ? bounds.maxX : bounds.maxY;
      if (Math.abs(line - info.line) <= EPS || Math.abs(opposite - info.line) <= EPS) ids.add(room.id);
    }
  }
  return [...ids];
}

function applyPerpendicularWallMove(room, info, delta) {
  const bounds = polygonBounds(room.polygon);
  if (!bounds) return null;
  const updated = { ...bounds };
  if (info.orientation === 'vertical') {
    if (Math.abs(bounds.minX - info.line) <= EPS) updated.minX += delta;
    else if (Math.abs(bounds.maxX - info.line) <= EPS) updated.maxX += delta;
    else return null;
  } else if (Math.abs(bounds.minY - info.line) <= EPS) updated.minY += delta;
  else if (Math.abs(bounds.maxY - info.line) <= EPS) updated.maxY += delta;
  else return null;
  if (updated.maxX - updated.minX <= EPS || updated.maxY - updated.minY <= EPS) return null;
  return setRoomFromBounds(room, updated);
}

export function moveWall(cbm, wallId, deltaX, deltaY) {
  const next = clone(cbm);
  const wall = next.walls.find((candidate) => candidate.id === wallId);
  if (!wall) throw new Error(`Wall '${wallId}' was not found.`);
  const info = wallInfo(wall);
  if (!info) throw new Error(`Wall '${wallId}' has unsupported geometry.`);
  const delta = info.orientation === 'vertical' ? Number(deltaX) : Number(deltaY);
  if (Math.abs(delta) <= EPS) return { cbm: next };
  const roomIds = roomIdsForWall(next, wall);
  if (roomIds.length === 0) throw new Error('Only walls attached to a room can be moved.');
  const limited = clampDeltaForRooms(next, roomIds, info.orientation === 'vertical' ? { deltaX: delta } : { deltaY: delta });
  const applied = info.orientation === 'vertical' ? limited.deltaX : limited.deltaY;
  let changed = 0;
  next.rooms = next.rooms.map((room) => {
    if (!roomIds.includes(room.id)) return room;
    const updated = applyPerpendicularWallMove(room, info, applied);
    if (updated) changed += 1;
    return updated || room;
  });
  if (changed === 0) throw new Error('This wall cannot be moved without breaking its room relationships.');
  return rebuildLevelGeometry(next, wall.level_id);
}

export function resizeWallEndpoint(cbm, wallId, endpoint, point, gridSize = GRID_STEP) {
  const next = clone(cbm);
  const wall = next.walls.find((candidate) => candidate.id === wallId);
  if (!wall) throw new Error(`Wall '${wallId}' was not found.`);
  const info = wallInfo(wall);
  if (!info) throw new Error(`Wall '${wallId}' has unsupported geometry.`);
  const coordinate = snapCoordinate(info.orientation === 'horizontal' ? point[0] : point[1], gridSize);
  const minimum = info.start + MIN_ROOM_DIMENSION;
  const maximum = info.end - MIN_ROOM_DIMENSION;
  const target = endpoint === 'start' ? clamp(coordinate, info.start - 20, minimum) : clamp(coordinate, maximum, info.end + 20);
  const direction = endpoint === 'start' ? -1 : 1;
  const delta = (target - (endpoint === 'start' ? info.start : info.end)) * direction;
  const roomIds = roomIdsForWall(next, wall);
  if (roomIds.length === 0) throw new Error('Only walls attached to a room have editable endpoints.');
  next.rooms = next.rooms.map((room) => {
    if (!roomIds.includes(room.id)) return room;
    const bounds = polygonBounds(room.polygon);
    if (!bounds) return room;
    const updated = { ...bounds };
    if (info.orientation === 'vertical') {
      if (Math.abs(bounds.minX - info.line) <= EPS || Math.abs(bounds.maxX - info.line) <= EPS) {
        if (endpoint === 'start') updated.minY += delta;
        else updated.maxY += delta;
      } else return room;
    } else if (Math.abs(bounds.minY - info.line) <= EPS || Math.abs(bounds.maxY - info.line) <= EPS) {
      if (endpoint === 'start') updated.minX += delta;
      else updated.maxX += delta;
    } else return room;
    if (updated.maxX - updated.minX <= EPS || updated.maxY - updated.minY <= EPS) return room;
    return setRoomFromBounds(room, updated);
  });
  return rebuildLevelGeometry(next, wall.level_id);
}

export function createWall(cbm, options = {}) {
  const next = clone(cbm);
  const levelId = options.levelId || defaultLevelId(next);
  const info = segmentInfo([options.start, options.end]);
  if (!info) throw new Error('A wall must be horizontal or vertical.');
  if (info.end - info.start < MIN_ROOM_DIMENSION) throw new Error(`A wall must be at least ${MIN_ROOM_DIMENSION} ft long.`);
  const room = (next.rooms || []).find((candidate) => candidate.id === options.roomId);
  if (!room || room.level_id !== levelId) throw new Error('Select a room on the active level to host the new partition wall.');
  const id = nextId(next, 'wall');
  next.walls = [
    ...next.walls,
    {
      id,
      level_id: levelId,
      start: pointAt(info, info.start),
      end: pointAt(info, info.end),
      thickness: Number(options.thickness) || DEFAULT_WALL_THICKNESS,
      height: Number(options.height) || DEFAULT_WALL_HEIGHT,
      wall_type: 'partition',
      material: 'brick_masonry',
      material_id: null,
      owner_room_id: room.id,
      shared_with_room_ids: [],
      shared_wall_id: null,
      is_shared: false,
      metadata: { editor_created: true },
    },
  ];
  return { cbm: next, wallId: id };
}

export function deleteWall(cbm, wallId) {
  const next = clone(cbm);
  const wall = next.walls.find((candidate) => candidate.id === wallId);
  if (!wall) throw new Error(`Wall '${wallId}' was not found.`);
  if (!wall.metadata?.editor_created) throw new Error('Structural walls are derived from room polygons. Edit the room instead.');
  next.walls = next.walls.filter((candidate) => candidate.id !== wallId);
  next.openings = next.openings.filter((opening) => opening.wall_id !== wallId);
  return { cbm: next };
}

function levelName(index) {
  if (index === 0) return 'Ground Floor';
  if (index === 1) return 'First Floor';
  return `Floor ${index}`;
}

export function fromLegacyPlan(data = {}) {
  const plot = data.plot || {};
  const width = Number(plot.width) || 50;
  const length = Number(plot.length) || 60;
  const legacyRooms = Array.isArray(data.rooms) ? data.rooms : [];
  const maxFloor = legacyRooms.reduce((highest, room) => Math.max(highest, Number(room.floor_level ?? 0)), 0);
  const floorCount = Math.max(Number(data.floors) || 1, maxFloor + 1);
  const levels = Array.from({ length: floorCount }, (_, index) => ({
    level_id: `lvl_${index}`,
    index,
    name: levelName(index),
    elevation: index * DEFAULT_WALL_HEIGHT,
    height: DEFAULT_WALL_HEIGHT,
    floor_to_floor_height: DEFAULT_WALL_HEIGHT,
    slab_thickness: 0.75,
    metadata: {},
  }));
  const boundary = [
    [0, 0],
    [width, 0],
    [width, length],
    [0, length],
  ];
  let cbm = {
    schema_version: CBM_SCHEMA_VERSION,
    project_id: String(data.id || data.project_id || 'web_editor_draft'),
    title: String(data.title || 'Modern Home'),
    description: data.description || '',
    unit_system: 'feet',
    coordinate_system: 'plot_origin_bottom_left',
    site: {
      site_id: 'site_primary',
      plot_width: width,
      plot_length: length,
      unit: 'feet',
      marla_size: plot.marla_size,
      total_area_sqft: plot.total_area_sqft || width * length,
      boundary,
      orientation: plot.orientation || null,
      road_access: plot.road_access || null,
      setbacks: plot.setbacks || { front: 0, rear: 0, left: 0, right: 0 },
      metadata: {},
    },
    levels,
    walls: [],
    rooms: [],
    openings: [],
    slabs: [],
    ceilings: [],
    stairs: [],
    roof: null,
    materials: [],
    material_estimate: data.material_estimate || null,
    metadata: { legacy_compatibility: data },
  };

  cbm.rooms = legacyRooms.map((room) => {
    const legacyY = Number(room.y) || 0;
    const roomWidth = Number(room.width) || 10;
    const roomLength = Number(room.length) || 10;
    const index = clamp(Number(room.floor_level ?? 0), 0, floorCount - 1);
    const bounds = clampBounds({
      minX: Number(room.x) || 0,
      minY: length - legacyY - roomLength,
      width: roomWidth,
      length: roomLength,
    }, cbm);
    return setRoomFromBounds({
      id: String(room.id || nextId(cbm, 'room')),
      level_id: `lvl_${index}`,
      name: String(room.name || 'Room'),
      room_type: String(room.type || 'generic'),
      color: room.color || null,
      ceiling_height: room.ceiling_height || DEFAULT_WALL_HEIGHT,
      furniture: room.furniture || [],
      metadata: room.metadata || {},
    }, bounds);
  });

  for (const level of levels) {
    const rebuilt = rebuildLevelGeometry(cbm, level.level_id);
    cbm = rebuilt.cbm;
  }

  cbm.slabs = levels.map((level) => ({
    id: stableId('slab', [cbm.project_id, level.level_id]),
    level_id: level.level_id,
    polygon: boundary,
    thickness: 0.75,
    material: 'reinforced_concrete',
    material_id: null,
    metadata: {},
  }));
  cbm.ceilings = levels.map((level) => ({
    id: stableId('ceiling', [cbm.project_id, level.level_id]),
    level_id: level.level_id,
    polygon: boundary,
    thickness: 0.5,
    material: 'gypsum_board',
    material_id: null,
    metadata: {},
  }));

  const openings = [...(data.doors || []).map((item) => ({ ...item, opening_type: 'door' })), ...(data.windows || []).map((item) => ({ ...item, opening_type: 'window' }))];
  for (const opening of openings) {
    const room = legacyRooms.find((candidate) => candidate.id === opening.room_name || candidate.name === opening.room_name);
    if (!room) continue;
    const index = clamp(Number(room.floor_level ?? 0), 0, floorCount - 1);
    const levelId = `lvl_${index}`;
    const roomBounds = polygonBounds(cbm.rooms.find((candidate) => candidate.id === room.id || candidate.name === room.name)?.polygon);
    if (!roomBounds) continue;
    const width = Number(opening.width) || 3.5;
    const legacyPosition = Number(opening.position) || 0;
    let orientationName = 'horizontal';
    let line = 0;
    let absoluteStart = 0;
    if (opening.wall === 'north') {
      line = roomBounds.maxY;
      absoluteStart = roomBounds.minX + legacyPosition;
    } else if (opening.wall === 'south') {
      line = roomBounds.minY;
      absoluteStart = roomBounds.minX + legacyPosition;
    } else if (opening.wall === 'east') {
      orientationName = 'vertical';
      line = roomBounds.maxX;
      absoluteStart = roomBounds.maxY - legacyPosition - width;
    } else {
      orientationName = 'vertical';
      line = roomBounds.minX;
      absoluteStart = roomBounds.maxY - legacyPosition - width;
    }
    const host = levelWalls(cbm, levelId).find((wall) => {
      const info = wallInfo(wall);
      return info && info.orientation === orientationName && Math.abs(info.line - line) <= EPS && info.start <= absoluteStart + EPS && info.end >= absoluteStart + width - EPS;
    });
    if (!host) continue;
    const hostInfo = wallInfo(host);
    const isDoor = opening.opening_type === 'door';
    cbm.openings.push({
      id: String(opening.id || nextId(cbm, 'opening')),
      wall_id: host.id,
      level_id: levelId,
      opening_type: isDoor ? 'door' : 'window',
      offset_from_start: round(absoluteStart - hostInfo.start, 3),
      width,
      height: isDoor ? 7 : 4,
      sill_height: isDoor ? 0 : 3,
      swing: isDoor ? 'inward_left' : 'sliding',
      metadata: { legacy: { room_name: room.name, wall: opening.wall, position: legacyPosition } },
    });
  }
  return cbm;
}

export function updateSiteDimensions(cbm, width, length) {
  let next = clone(cbm);
  const oldWidth = Number(next?.site?.plot_width) || 0;
  const oldLength = Number(next?.site?.plot_length) || 0;
  if (oldWidth <= 0 || oldLength <= 0 || Number(width) <= 0 || Number(length) <= 0) {
    throw new Error('Plot dimensions must be positive.');
  }
  const scaleX = Number(width) / oldWidth;
  const scaleY = Number(length) / oldLength;
  const scalePoint = (point) => [round(Number(point[0]) * scaleX, 3), round(Number(point[1]) * scaleY, 3)];
  const scalePolygon = (polygon) => (Array.isArray(polygon) ? polygon.map(scalePoint) : polygon);

  next.site.plot_width = round(width, 3);
  next.site.plot_length = round(length, 3);
  next.site.total_area_sqft = round(Number(width) * Number(length));
  next.site.boundary = [[0, 0], [round(width, 3), 0], [round(width, 3), round(length, 3)], [0, round(length, 3)]];

  next.rooms = (next.rooms || []).map((room) => {
    const updated = { ...room, polygon: scalePolygon(room.polygon) };
    const bounds = polygonBounds(updated.polygon);
    return bounds ? setRoomFromBounds(updated, bounds) : updated;
  });
  next.walls = (next.walls || []).map((wall) => ({ ...wall, start: scalePoint(wall.start), end: scalePoint(wall.end) }));
  next.openings = (next.openings || []).map((opening) => {
    const wall = next.walls.find((candidate) => candidate.id === opening.wall_id);
    const info = wall ? wallInfo(wall) : null;
    const factor = info?.orientation === 'horizontal' ? scaleX : scaleY;
    return {
      ...opening,
      offset_from_start: round(Number(opening.offset_from_start) * factor, 3),
      width: round(Number(opening.width) * factor, 3),
    };
  });
  next.stairs = (next.stairs || []).map((stair) => ({ ...stair, start_point: scalePoint(stair.start_point), end_point: scalePoint(stair.end_point) }));
  next.slabs = (next.slabs || []).map((slab) => ({ ...slab, polygon: scalePolygon(slab.polygon) }));
  next.ceilings = (next.ceilings || []).map((panel) => ({ ...panel, polygon: scalePolygon(panel.polygon) }));
  if (next.roof?.polygon) next.roof = { ...next.roof, polygon: scalePolygon(next.roof.polygon) };

  for (const level of sortedLevels(next)) {
    const rebuilt = rebuildLevelGeometry(next, level.level_id);
    next = rebuilt.cbm;
  }
  return next;
}

export function toLegacyPlan(cbm) {
  const width = Number(cbm?.site?.plot_width) || 50;
  const length = Number(cbm?.site?.plot_length) || 60;
  const plot = {
    width,
    length,
    unit: cbm?.site?.unit || 'feet',
    marla_size: cbm?.site?.marla_size,
    total_area_sqft: cbm?.site?.total_area_sqft || width * length,
    setbacks: cbm?.site?.setbacks || undefined,
  };
  const levelByRoom = new Map((cbm?.rooms || []).map((room) => [room.id, (cbm.levels || []).find((level) => level.level_id === room.level_id)]));
  const rooms = (cbm?.rooms || []).map((room) => {
    const bounds = polygonBounds(room.polygon) || { minX: 0, minY: 0, maxX: 0, maxY: 0, width: 0, length: 0 };
    return {
      id: room.id,
      name: room.name,
      type: room.room_type,
      x: round(bounds.minX, 3),
      y: round(length - bounds.maxY, 3),
      width: round(bounds.width, 3),
      length: round(bounds.length, 3),
      sqft: room.area_sqft || round(bounds.width * bounds.length),
      floor_level: levelByRoom.get(room.id)?.index ?? 0,
      color: room.color,
      furniture: room.furniture || [],
    };
  });
  const wallById = new Map((cbm?.walls || []).map((wall) => [wall.id, wall]));
  const doors = [];
  const windows = [];
  for (const opening of cbm?.openings || []) {
    const wall = wallById.get(opening.wall_id);
    if (!wall) continue;
    const info = wallInfo(wall);
    if (!info) continue;
    const absoluteStart = info.start + Number(opening.offset_from_start);
    const absoluteEnd = absoluteStart + Number(opening.width);
    const room = (cbm.rooms || []).find((candidate) => {
      if (candidate.level_id !== opening.level_id) return false;
      const bounds = polygonBounds(candidate.polygon);
      if (!bounds) return false;
      if (info.orientation === 'horizontal') {
        return Math.abs(info.line - bounds.minY) <= EPS || Math.abs(info.line - bounds.maxY) <= EPS;
      }
      return Math.abs(info.line - bounds.minX) <= EPS || Math.abs(info.line - bounds.maxX) <= EPS;
    });
    const roomBounds = room ? polygonBounds(room.polygon) : null;
    let wallDirection = info.orientation === 'horizontal' ? 'north' : 'east';
    let position = 0;
    if (roomBounds) {
      if (info.orientation === 'horizontal') {
        wallDirection = Math.abs(info.line - roomBounds.maxY) <= EPS ? 'north' : 'south';
        position = round(absoluteStart - roomBounds.minX, 3);
      } else {
        wallDirection = Math.abs(info.line - roomBounds.maxX) <= EPS ? 'east' : 'west';
        position = round(roomBounds.maxY - absoluteEnd, 3);
      }
    }
    const item = {
      id: opening.id,
      room_name: room?.name || opening.metadata?.legacy?.room_name || '',
      wall: wallDirection,
      position,
      width: opening.width,
    };
    if (opening.opening_type === 'door') doors.push(item);
    else windows.push({ ...item, height: opening.height, sill_height: opening.sill_height });
  }
  return {
    id: cbm?.project_id || 'web_editor_draft',
    title: cbm?.title || 'Modern Home',
    plot,
    rooms,
    doors,
    windows,
    material_estimate: cbm?.material_estimate || null,
    warnings: [],
    disclaimer: 'AI-generated concept. Verify dimensions/bylaws with licensed architect/engineer and local authority before construction.',
  };
}

export function createHistory(present) {
  return { past: [], present: clone(present), future: [] };
}

export function commitHistory(state, next) {
  if (!state || !next) return state;
  return {
    past: [...state.past, clone(state.present)].slice(-HISTORY_LIMIT),
    present: clone(next),
    future: [],
  };
}

export function undoHistory(state) {
  if (!state?.past?.length) return state;
  return {
    past: state.past.slice(0, -1),
    present: state.past[state.past.length - 1],
    future: [clone(state.present), ...state.future].slice(0, HISTORY_LIMIT),
  };
}

export function redoHistory(state) {
  if (!state?.future?.length) return state;
  return {
    past: [...state.past, clone(state.present)].slice(-HISTORY_LIMIT),
    present: state.future[0],
    future: state.future.slice(1),
  };
}
