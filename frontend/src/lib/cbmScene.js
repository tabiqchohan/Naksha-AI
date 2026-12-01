const SCENE_SCHEMA = 'nakshai.scene.v1';
const EPS = 1e-4;

function number(value, fallback = 0) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function round(value, places = 3) {
  const factor = 10 ** places;
  return Math.round(number(value) * factor) / factor;
}

function clone(value) {
  return value === undefined ? value : JSON.parse(JSON.stringify(value));
}

function boundsOf(points) {
  if (!Array.isArray(points) || points.length === 0) return null;
  const xs = points.map((point) => number(point[0]));
  const zs = points.map((point) => number(point[1]));
  return {
    minX: Math.min(...xs),
    maxX: Math.max(...xs),
    minZ: Math.min(...zs),
    maxZ: Math.max(...zs),
    width: Math.max(...xs) - Math.min(...xs),
    depth: Math.max(...zs) - Math.min(...zs),
  };
}

function centerOf(points) {
  const bounds = boundsOf(points);
  if (!bounds) return [0, 0];
  return [(bounds.minX + bounds.maxX) / 2, (bounds.minZ + bounds.maxZ) / 2];
}

function normalizeWall(wall) {
  const start = [number(wall?.start?.[0]), number(wall?.start?.[1])];
  const end = [number(wall?.end?.[0]), number(wall?.end?.[1])];
  const forward = start[0] < end[0] || (Math.abs(start[0] - end[0]) <= EPS && start[1] <= end[1]);
  return {
    ...wall,
    start: forward ? start : end,
    end: forward ? end : start,
  };
}

function wallKey(wall) {
  if (wall.shared_wall_id) return `${wall.level_id}|shared:${wall.shared_wall_id}`;
  const start = wall.start.map((value) => round(value, 2)).join(',');
  const end = wall.end.map((value) => round(value, 2)).join(',');
  return `${wall.level_id}|segment:${start}|${end}`;
}

function sceneWall(wall, plotLength) {
  const start = [number(wall.start[0]), plotLength - number(wall.start[1])];
  const end = [number(wall.end[0]), plotLength - number(wall.end[1])];
  const dx = end[0] - start[0];
  const dz = end[1] - start[1];
  const length = Math.hypot(dx, dz);
  if (length <= EPS) throw new Error(`Wall '${wall.id}' has zero length.`);
  return {
    id: wall.id,
    levelId: wall.level_id,
    sourceIds: wall.sourceIds || [wall.id],
    start,
    end,
    midpoint: [(start[0] + end[0]) / 2, (start[1] + end[1]) / 2],
    direction: [dx / length, dz / length],
    length: round(length),
    angle: round(-Math.atan2(dz, dx), 5),
    thickness: number(wall.thickness, 0.75),
    height: number(wall.height, 11),
    wallType: wall.wall_type || 'exterior',
    material: wall.material || 'brick_masonry',
    isShared: Boolean(wall.is_shared),
    sharedWallId: wall.shared_wall_id || null,
  };
}

function pointAlong(wall, offset) {
  return [
    round(wall.start[0] + wall.direction[0] * offset),
    round(wall.start[1] + wall.direction[1] * offset),
  ];
}

function makeWallSegments(wall, openings) {
  const segments = [];
  const wallOpenings = openings
    .filter((opening) => opening.wallId === wall.id)
    .sort((first, second) => first.offset - second.offset);
  let cursor = 0;
  const push = (startOffset, endOffset, bottom = 0, top = wall.height) => {
    if (endOffset - startOffset <= EPS || top - bottom <= EPS) return;
    const middle = (startOffset + endOffset) / 2;
    segments.push({
      id: `${wall.id}:segment:${segments.length + 1}`,
      wallId: wall.id,
      levelId: wall.levelId,
      startOffset: round(startOffset),
      endOffset: round(endOffset),
      bottom: round(bottom),
      top: round(top),
      center: pointAlong(wall, middle),
      angle: wall.angle,
      length: round(endOffset - startOffset),
      height: round(top - bottom),
      elevation: 0,
      wallType: wall.wallType,
      material: wall.material,
    });
  };

  for (const opening of wallOpenings) {
    if (opening.offset + opening.width > wall.length + EPS) {
      throw new Error(`Opening '${opening.id}' exceeds host wall '${wall.id}'.`);
    }
    if (opening.sill + opening.height > wall.height + EPS) {
      throw new Error(`Opening '${opening.id}' exceeds host wall height '${wall.id}'.`);
    }
    push(cursor, opening.offset);
    push(opening.offset, opening.offset + opening.width, 0, opening.sill);
    push(opening.offset, opening.offset + opening.width, opening.sill + opening.height, wall.height);
    cursor = Math.max(cursor, opening.offset + opening.width);
  }
  push(cursor, wall.length);
  return segments;
}

function sceneOpenings(cbm, wallsById, sourceWallMap) {
  return (cbm.openings || []).map((opening) => {
    const canonicalWallId = sourceWallMap.get(opening.wall_id) || opening.wall_id;
    const wall = wallsById.get(canonicalWallId);
    if (!wall) throw new Error(`Opening '${opening.id}' references missing host wall '${opening.wall_id}'.`);
    const offset = number(opening.offset_from_start);
    const width = number(opening.width);
    const sill = number(opening.sill_height);
    const height = number(opening.height);
    return {
      id: opening.id,
      wallId: wall.id,
      sourceWallId: opening.wall_id,
      levelId: opening.level_id || wall.levelId,
      type: opening.opening_type || 'door',
      offset: round(offset),
      width: round(width),
      height: round(height),
      sill: round(sill),
      center: pointAlong(wall, offset + width / 2),
      angle: wall.angle,
      frameY: round(sill + height / 2),
      swing: opening.swing || null,
      metadata: clone(opening.metadata || {}),
    };
  });
}

function sceneFurniture(cbm, plotLength) {
  const items = [];
  for (const room of cbm.rooms || []) {
    for (const item of room.furniture || []) {
      const width = number(item.width, 4);
      const length = number(item.length, 3);
      const x = number(item.x) + width / 2;
      const z = plotLength - (number(item.y) + length / 2);
      items.push({
        id: item.id || `${room.id}:furniture:${items.length + 1}`,
        levelId: room.level_id,
        roomId: room.id,
        type: item.type || 'generic',
        center: [round(x), round(z)],
        width: round(width),
        depth: round(length),
        height: round(number(item.height, 2.5)),
      });
    }
  }
  return items;
}

function sceneRoof(cbm, levels, site) {
  const top = levels[levels.length - 1] || { elevation: 0, height: 11 };
  const source = cbm.roof || {};
  const polygon = Array.isArray(source.polygon) && source.polygon.length >= 3
    ? source.polygon.map((point) => [number(point[0]), site.length - number(point[1])])
    : [[0, 0], [site.width, 0], [site.width, site.length], [0, site.length]];
  return {
    id: source.id || `${cbm.project_id || 'project'}:roof`,
    type: source.roof_type || 'flat_parapet',
    overhang: number(source.overhang, 1),
    pitchAngle: number(source.pitch_angle),
    elevation: round(number(source.elevation, number(top.elevation) + number(top.height))),
    polygon,
    bounds: boundsOf(polygon),
    dimensions: clone(source.dimensions || {}),
    parapetHeight: 3,
    source: cbm.roof ? 'cbm' : 'deterministic_default',
  };
}

function sceneExterior(cbm, site, roof, levels) {
  const boundary = site.boundary;
  const boundaryWalls = boundary.map((point, index) => {
    const next = boundary[(index + 1) % boundary.length];
    return {
      id: `${cbm.project_id || 'project'}:boundary:${index + 1}`,
      start: point,
      end: next,
      height: 3.2,
      thickness: 0.5,
    };
  });
  const frontZ = Math.min(...boundary.map((point) => point[1]));
  const centerX = site.center[0];
  const groundElevation = number(levels[0]?.elevation, 0);
  return {
    boundaryWalls,
    gate: {
      id: `${cbm.project_id || 'project'}:gate`,
      center: [centerX, frontZ],
      width: 10,
      height: 4.5,
      thickness: 0.4,
    },
    porch: {
      id: `${cbm.project_id || 'project'}:porch`,
      center: [centerX, frontZ + 4],
      width: 14,
      depth: 7,
      elevation: groundElevation,
      thickness: 0.5,
    },
    facade: {
      id: `${cbm.project_id || 'project'}:facade`,
      elevation: groundElevation,
      top: roof.elevation,
      frontZ,
    },
    source: 'deterministic_presentation_default',
  };
}

function validateScene(scene, cbm) {
  const issues = [];
  const levelIds = new Set(scene.levels.map((level) => level.levelId));
  const wallIds = new Set(scene.walls.map((wall) => wall.id));
  for (const room of cbm.rooms || []) {
    if (!levelIds.has(room.level_id)) issues.push(`Room '${room.id}' has invalid level ownership.`);
  }
  for (const opening of scene.openings) {
    if (!wallIds.has(opening.wallId)) issues.push(`Opening '${opening.id}' has no canonical host wall.`);
    if (!levelIds.has(opening.levelId)) issues.push(`Opening '${opening.id}' has invalid level ownership.`);
  }
  for (const stair of scene.stairs) {
    if (!levelIds.has(stair.levelId) || !levelIds.has(stair.targetLevelId)) {
      issues.push(`Stair '${stair.id}' references an invalid level.`);
    }
  }
  if (scene.counts.rooms !== (cbm.rooms || []).length) issues.push('Room geometry count does not match CBM.');
  if (scene.counts.openings !== (cbm.openings || []).length) issues.push('Opening geometry count does not match CBM.');
  if (scene.counts.stairs !== (cbm.stairs || []).length) issues.push('Stair geometry count does not match CBM.');
  if (issues.length) throw new Error(issues.join(' '));
  return { valid: true, issues: [] };
}

export function buildCbmScene(cbm) {
  if (!cbm || typeof cbm !== 'object') throw new Error('A canonical building model is required.');
  if (!cbm.site) throw new Error('CBM site geometry is missing.');
  const plotLength = number(cbm.site.plot_length);
  const plotWidth = number(cbm.site.plot_width);
  if (plotLength <= 0 || plotWidth <= 0) throw new Error('CBM plot dimensions must be positive.');

  const levels = (cbm.levels || [])
    .map((level, order) => ({
      levelId: level.level_id,
      index: number(level.index, order),
      name: level.name || `Level ${order + 1}`,
      elevation: round(number(level.elevation, order * 11)),
      height: round(number(level.height, 11)),
      slabThickness: round(number(level.slab_thickness, 0.75)),
      floorY: round(number(level.elevation, order * 11)),
      ceilingY: round(number(level.elevation, order * 11) + number(level.height, 11)),
    }))
    .sort((first, second) => first.index - second.index);
  if (!levels.length) throw new Error('CBM must contain at least one level.');

  const sourceWalls = (cbm.walls || []).map(normalizeWall);
  const wallGroups = new Map();
  for (const wall of sourceWalls) {
    const key = wallKey(wall);
    if (!wallGroups.has(key)) wallGroups.set(key, { ...clone(wall), sourceIds: [] });
    const group = wallGroups.get(key);
    group.sourceIds.push(wall.id);
    if (wall.wall_type === 'exterior' && group.wall_type !== 'exterior') {
      group.wall_type = wall.wall_type;
      group.height = wall.height;
      group.thickness = wall.thickness;
      group.material = wall.material;
    }
  }
  const canonicalIds = new Map(
    [...wallGroups.entries()].map(([key, wall]) => [
      key,
      wall.shared_wall_id ? `wall:${wall.shared_wall_id}` : wall.sourceIds.slice().sort().join('|'),
    ])
  );
  const walls = [...wallGroups.entries()].map(([key, wall]) => ({ ...wall, id: canonicalIds.get(key) }));
  const sourceWallMap = new Map();
  for (const [key, wall] of wallGroups) {
    for (const sourceId of wall.sourceIds) sourceWallMap.set(sourceId, canonicalIds.get(key));
  }
  const sceneWalls = walls.map((wall) => sceneWall(wall, plotLength));
  const wallsById = new Map(sceneWalls.map((wall) => [wall.id, wall]));
  const openings = sceneOpenings(cbm, wallsById, sourceWallMap);

  const rooms = (cbm.rooms || []).map((room) => {
    const polygon = (room.polygon || []).map((point) => [round(number(point[0])), round(plotLength - number(point[1]))]);
    const bounds = boundsOf(polygon);
    const level = levels.find((candidate) => candidate.levelId === room.level_id);
    return {
      id: room.id,
      levelId: room.level_id,
      name: room.name,
      type: room.room_type,
      polygon,
      bounds,
      center: centerOf(polygon),
      areaSqFt: number(room.area_sqft),
      color: room.color || null,
      elevation: level ? level.elevation : 0,
      ceilingHeight: number(room.ceiling_height, level?.height || 11),
    };
  });

  const slabSource = (cbm.slabs || []).length ? cbm.slabs : levels.map((level) => ({
    id: `${cbm.project_id || 'project'}:slab:${level.levelId}`,
    level_id: level.levelId,
    polygon: cbm.site.boundary,
    thickness: level.slabThickness,
    material: 'reinforced_concrete',
  }));
  const ceilingSource = (cbm.ceilings || []).length ? cbm.ceilings : levels.map((level) => ({
    id: `${cbm.project_id || 'project'}:ceiling:${level.levelId}`,
    level_id: level.levelId,
    polygon: cbm.site.boundary,
    thickness: 0.5,
    material: 'gypsum_board',
  }));
  const mapPanels = (panels) => (panels || []).map((panel) => {
    const polygon = (panel.polygon || []).map((point) => [round(number(point[0])), round(plotLength - number(point[1]))]);
    const level = levels.find((candidate) => candidate.levelId === panel.level_id);
    return {
      id: panel.id,
      levelId: panel.level_id,
      polygon,
      bounds: boundsOf(polygon),
      elevation: round(number(level?.floorY, 0)),
      thickness: number(panel.thickness, 0.5),
      material: panel.material || 'reinforced_concrete',
    };
  });

  const levelById = new Map(levels.map((level) => [level.levelId, level]));
  const stairs = (cbm.stairs || []).map((stair) => {
    const startLevel = levelById.get(stair.level_id);
    const targetLevel = levelById.get(stair.target_level_id);
    if (!startLevel || !targetLevel) throw new Error(`Stair '${stair.id}' references an invalid level.`);
    const start = [number(stair.start_point?.[0]), plotLength - number(stair.start_point?.[1])];
    const end = [number(stair.end_point?.[0]), plotLength - number(stair.end_point?.[1])];
    const dx = end[0] - start[0];
    const dz = end[1] - start[1];
    const run = Math.hypot(dx, dz) || number(stair.run, 12);
    const riserCount = Math.max(1, Math.round(number(stair.riser_count, 18)));
    const totalRise = targetLevel.floorY - startLevel.floorY;
    const perStepRise = Math.abs(totalRise) > EPS ? totalRise / riserCount : number(stair.rise, 0) / riserCount;
    const tread = run / riserCount;
    const direction = run > EPS ? [dx / run, dz / run] : [0, 1];
    const steps = Array.from({ length: riserCount }, (_, index) => ({
      id: `${stair.id}:step:${index + 1}`,
      center: [round(start[0] + direction[0] * tread * (index + 0.5)), round(start[1] + direction[1] * tread * (index + 0.5))],
      elevation: round(startLevel.floorY + perStepRise * (index + 1) - 0.15),
      width: round(number(stair.width, 3.5)),
      depth: round(tread * 0.9),
      angle: round(-Math.atan2(direction[1], direction[0]), 5),
    }));
    return {
      id: stair.id,
      levelId: stair.level_id,
      targetLevelId: stair.target_level_id,
      start,
      end,
      width: round(number(stair.width, 3.5)),
      riserCount,
      rise: round(perStepRise),
      reportedRise: round(number(stair.rise, totalRise)),
      totalRise: round(totalRise),
      baseElevation: startLevel.floorY,
      topElevation: targetLevel.floorY,
      steps,
    };
  });

  const siteBoundary = (cbm.site.boundary || []).map((point) => [round(number(point[0])), round(plotLength - number(point[1]))]);
  const fallbackBoundary = [[0, 0], [round(plotWidth), 0], [round(plotWidth), round(plotLength)], [0, round(plotLength)]];
  const site = {
    width: round(plotWidth),
    length: round(plotLength),
    unit: cbm.site.unit || 'feet',
    setbacks: clone(cbm.site.setbacks || {}),
    boundary: siteBoundary.length >= 3 ? siteBoundary : fallbackBoundary,
    bounds: boundsOf(siteBoundary.length >= 3 ? siteBoundary : fallbackBoundary),
    center: [round(plotWidth / 2), round(plotLength / 2)],
    groundY: -0.2,
    plinth: { width: round(plotWidth + 2), depth: round(plotLength + 2), thickness: 1.2, elevation: 0 },
  };
  const roof = sceneRoof(cbm, levels, site);
  const exterior = sceneExterior(cbm, site, roof, levels);
  const wallSegments = sceneWalls.flatMap((wall) => makeWallSegments(wall, openings));

  const scene = {
    schema: SCENE_SCHEMA,
    projectId: cbm.project_id || 'project',
    title: cbm.title || 'Building',
    units: 'feet',
    coordinateSystem: 'x_east_y_up_z_south',
    site,
    levels,
    rooms,
    walls: sceneWalls,
    wallSegments,
    openings,
    slabs: mapPanels(slabSource),
    ceilings: mapPanels(ceilingSource),
    stairs,
    furniture: sceneFurniture(cbm, plotLength),
    roof,
    exterior,
    counts: {
      levels: levels.length,
      rooms: rooms.length,
      walls: sceneWalls.length,
      sourceWalls: sourceWalls.length,
      wallSegments: wallSegments.length,
      openings: openings.length,
      slabs: slabSource.length,
      ceilings: ceilingSource.length,
      stairs: stairs.length,
      furniture: (cbm.rooms || []).reduce((total, room) => total + (room.furniture || []).length, 0),
    },
    validation: { valid: true, issues: [] },
  };
  scene.validation = validateScene(scene, cbm);
  return scene;
}

export function sceneLevelsForMode(scene, mode) {
  if (!scene?.levels) return [];
  if (mode === 'ground') return scene.levels.filter((level) => level.index === 0);
  if (mode === 'upper') return scene.levels.filter((level) => level.index > 0);
  return scene.levels;
}

export function sceneFingerprint(scene) {
  return JSON.stringify({
    schema: scene.schema,
    projectId: scene.projectId,
    walls: scene.walls.map((wall) => [wall.id, wall.start, wall.end, wall.thickness, wall.height]),
    openings: scene.openings.map((opening) => [opening.id, opening.wallId, opening.offset, opening.width, opening.sill, opening.height]),
    levels: scene.levels.map((level) => [level.levelId, level.elevation, level.height]),
    stairs: scene.stairs.map((stair) => [stair.id, stair.levelId, stair.targetLevelId, stair.start, stair.end]),
  });
}
