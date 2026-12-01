import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import {
  X,
  RotateCcw,
  Palette,
  Home,
  DoorOpen,
  Columns,
  PaintBucket,
  ChevronRight,
  Layers,
  Sun,
  Eye,
  AlertTriangle,
} from 'lucide-react';

import { buildCbmScene } from '../lib/cbmScene';
import { disposeObject3D } from '../lib/threeDisposal';

const CATEGORY_COLORS = {
  exterior: '#e7e5e4',
  interior: '#f8fafc',
  roof: '#475569',
  boundary: '#78716c',
  slab: '#cbd5e1',
  ceiling: '#f1f5f9',
  door: '#78350f',
  window: '#93c5fd',
  furniture: '#8b5cf6',
  ground: '#94a3b8',
  parapet: '#d6d3d1',
  porch: '#d4d4d8',
};

const COLOR_OPTIONS = [
  { name: 'Cream', value: '#e7e5e4' },
  { name: 'Ivory', value: '#f5f5f4' },
  { name: 'Warm Grey', value: '#d6d3d1' },
  { name: 'Sandy', value: '#fcd34d' },
  { name: 'Terracotta', value: '#fb923c' },
  { name: 'Sky Blue', value: '#93c5fd' },
];

const VIEW_MODES = [
  { id: 'exterior', label: 'Exterior' },
  { id: 'interior', label: 'Interior' },
  { id: 'complete', label: 'Complete' },
];

const LEVEL_MODES = [
  { id: 'all', label: 'All' },
  { id: 'active', label: 'Active' },
  { id: 'ground', label: 'Ground' },
  { id: 'upper', label: 'Upper' },
];

function pointAlong(wall, offset) {
  return [
    wall.start[0] + wall.direction[0] * offset,
    wall.start[1] + wall.direction[1] * offset,
  ];
}

function registerObject(object, category, ctx) {
  const list = ctx.categoryObjects.get(category) || [];
  list.push(object);
  ctx.categoryObjects.set(category, list);
}

function materialFor(category, ctx, options = {}) {
  const key = `${category}:${JSON.stringify(options)}`;
  if (ctx.materialCache.has(key)) return ctx.materialCache.get(key);
  const material = new THREE.MeshStandardMaterial({
    color: options.color || CATEGORY_COLORS[category] || '#cbd5e1',
    roughness: options.roughness ?? 0.7,
    metalness: options.metalness ?? 0.05,
    transparent: Boolean(options.transparent),
    opacity: options.opacity ?? 1,
    side: options.side || THREE.FrontSide,
  });
  ctx.materialCache.set(key, material);
  const list = ctx.materials.get(category) || [];
  list.push(material);
  ctx.materials.set(category, list);
  return material;
}

function addBox(parent, options, ctx) {
  const {
    center,
    width,
    height,
    depth,
    y,
    angle = 0,
    category = 'exterior',
    levelId = null,
    materialOptions,
    castShadow = true,
    receiveShadow = true,
  } = options;
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(Math.max(width, 0.01), Math.max(height, 0.01), Math.max(depth, 0.01)),
    materialFor(category, ctx, materialOptions)
  );
  mesh.position.set(center[0], y, center[1]);
  mesh.rotation.y = angle;
  mesh.castShadow = castShadow;
  mesh.receiveShadow = receiveShadow;
  if (levelId) mesh.userData.levelId = levelId;
  registerObject(mesh, category, ctx);
  parent.add(mesh);
  return mesh;
}

function addPolygon(parent, polygon, options, ctx) {
  if (!Array.isArray(polygon) || polygon.length < 3) return null;
  const shape = new THREE.Shape();
  polygon.forEach(([x, z], index) => {
    if (index === 0) shape.moveTo(x, -z);
    else shape.lineTo(x, -z);
  });
  shape.closePath();
  const geometry = options.thickness
    ? new THREE.ExtrudeGeometry(shape, { depth: options.thickness, bevelEnabled: false })
    : new THREE.ShapeGeometry(shape);
  const mesh = new THREE.Mesh(geometry, materialFor(options.category || 'slab', ctx, options.materialOptions));
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = options.y;
  mesh.castShadow = Boolean(options.castShadow);
  mesh.receiveShadow = true;
  if (options.levelId) mesh.userData.levelId = options.levelId;
  registerObject(mesh, options.category || 'slab', ctx);
  parent.add(mesh);
  return mesh;
}

function buildOpeningFrames(group, model, level, wall, opening, ctx) {
  const levelId = level.levelId;
  const y = level.elevation + opening.sill + opening.height / 2;
  const depth = wall.thickness + 0.14;
  const left = pointAlong(wall, opening.offset + 0.18);
  const right = pointAlong(wall, opening.offset + opening.width - 0.18);
  addBox(group, {
    center: left,
    width: 0.36,
    height: opening.height,
    depth,
    y,
    angle: opening.angle,
    category: 'door',
    levelId,
  }, ctx);
  addBox(group, {
    center: right,
    width: 0.36,
    height: opening.height,
    depth,
    y,
    angle: opening.angle,
    category: 'door',
    levelId,
  }, ctx);
  addBox(group, {
    center: opening.center,
    width: opening.width,
    height: 0.36,
    depth,
    y: level.elevation + opening.sill + opening.height - 0.18,
    angle: opening.angle,
    category: 'door',
    levelId,
  }, ctx);

  if (opening.type === 'window' || opening.type === 'ventilator') {
    addBox(group, {
      center: opening.center,
      width: opening.width,
      height: 0.3,
      depth,
      y: level.elevation + opening.sill + 0.15,
      angle: opening.angle,
      category: 'door',
      levelId,
    }, ctx);
    addBox(group, {
      center: opening.center,
      width: Math.max(opening.width - 0.5, 0.1),
      height: Math.max(opening.height - 0.5, 0.1),
      depth: 0.08,
      y,
      angle: opening.angle,
      category: 'window',
      levelId,
      materialOptions: { transparent: true, opacity: 0.58, roughness: 0.15, metalness: 0.2 },
      castShadow: false,
    }, ctx);
    return;
  }

  addBox(group, {
    center: opening.center,
    width: Math.max(opening.width - 0.45, 0.1),
    height: Math.max(opening.height - 0.35, 0.1),
    depth: 0.16,
    y: level.elevation + opening.sill + (opening.height - 0.35) / 2,
    angle: opening.angle,
    category: 'door',
    levelId,
    materialOptions: { color: opening.type === 'arch' ? '#d6d3d1' : undefined },
  }, ctx);
}

function buildRoof(group, model, ctx, roofStyle) {
  const roof = model.roof;
  if (!roof?.bounds) return;
  const center = [(roof.bounds.minX + roof.bounds.maxX) / 2, (roof.bounds.minZ + roof.bounds.maxZ) / 2];
  const width = roof.bounds.width + roof.overhang * 2;
  const depth = roof.bounds.depth + roof.overhang * 2;
  const topLevelId = model.levels[model.levels.length - 1]?.levelId || null;
  const style = roofStyle === 'original' ? roof.type : roofStyle;

  if (style === 'gable' || style === 'hip') {
    const peak = style === 'hip' ? 5.5 : 7;
    const shape = new THREE.Shape();
    shape.moveTo(-width / 2, 0);
    shape.lineTo(0, peak);
    shape.lineTo(width / 2, 0);
    shape.closePath();
    const mesh = new THREE.Mesh(
      new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false }),
      materialFor('roof', ctx, { color: customization.roofColor })
    );
    mesh.position.set(center[0], roof.elevation, center[1] - depth / 2);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.userData.levelId = topLevelId;
    registerObject(mesh, 'roof', ctx);
    group.add(mesh);
  } else if (style === 'dome') {
    const mesh = new THREE.Mesh(
      new THREE.SphereGeometry(Math.min(width, depth) / 2.2, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2),
      materialFor('roof', ctx, { color: customization.roofColor })
    );
    mesh.position.set(center[0], roof.elevation, center[1]);
    mesh.scale.y = 0.55;
    mesh.castShadow = true;
    mesh.userData.levelId = topLevelId;
    registerObject(mesh, 'roof', ctx);
    group.add(mesh);
  } else {
    addBox(group, {
      center,
      width,
      height: 0.8,
      depth,
      y: roof.elevation + 0.4,
      category: 'roof',
      levelId: topLevelId,
      materialOptions: { color: customization.roofColor },
    }, ctx);
  }

  const parapetHeight = roof.parapetHeight || 3;
  addBox(group, {
    center: [center[0], roof.bounds.minZ - 0.3],
    width: roof.bounds.width + 0.6,
    height: parapetHeight,
    depth: 0.5,
    y: roof.elevation + parapetHeight / 2,
    category: 'parapet',
    levelId: topLevelId,
  }, ctx);
  addBox(group, {
    center: [center[0], roof.bounds.maxZ + 0.3],
    width: roof.bounds.width + 0.6,
    height: parapetHeight,
    depth: 0.5,
    y: roof.elevation + parapetHeight / 2,
    category: 'parapet',
    levelId: topLevelId,
  }, ctx);
  addBox(group, {
    center: [roof.bounds.minX - 0.3, center[1]],
    width: 0.5,
    height: parapetHeight,
    depth: roof.bounds.depth + 0.6,
    y: roof.elevation + parapetHeight / 2,
    category: 'parapet',
    levelId: topLevelId,
  }, ctx);
  addBox(group, {
    center: [roof.bounds.maxX + 0.3, center[1]],
    width: 0.5,
    height: parapetHeight,
    depth: roof.bounds.depth + 0.6,
    y: roof.elevation + parapetHeight / 2,
    category: 'parapet',
    levelId: topLevelId,
  }, ctx);
}

function buildExterior(group, model, ctx) {
  const frontZ = Math.min(...model.exterior.boundaryWalls.map((wall) => Math.min(wall.start[1], wall.end[1])));
  for (const wall of model.exterior.boundaryWalls) {
    const isFront = Math.abs(wall.start[1] - frontZ) <= 1e-3 && Math.abs(wall.end[1] - frontZ) <= 1e-3;
    const length = Math.hypot(wall.end[0] - wall.start[0], wall.end[1] - wall.start[1]);
    if (isFront && length > model.exterior.gate.width + 1) {
      const gapStart = (length - model.exterior.gate.width) / 2;
      for (const offset of [gapStart / 2, length - gapStart / 2]) {
        const ratio = offset / length;
        addBox(group, {
          center: [wall.start[0] + (wall.end[0] - wall.start[0]) * ratio, frontZ],
          width: gapStart,
          height: wall.height,
          depth: wall.thickness,
          y: wall.height / 2,
          category: 'boundary',
        }, ctx);
      }
      continue;
    }
    addBox(group, {
      center: [(wall.start[0] + wall.end[0]) / 2, (wall.start[1] + wall.end[1]) / 2],
      width: length,
      height: wall.height,
      depth: wall.thickness,
      y: wall.height / 2,
      angle: -Math.atan2(wall.end[1] - wall.start[1], wall.end[0] - wall.start[0]),
      category: 'boundary',
    }, ctx);
  }
  addBox(group, {
    center: model.exterior.gate.center,
    width: model.exterior.gate.width,
    height: model.exterior.gate.height,
    depth: model.exterior.gate.thickness,
    y: model.exterior.gate.height / 2,
    category: 'door',
    materialOptions: { color: '#0f172a', roughness: 0.5 },
  }, ctx);
  addBox(group, {
    center: model.exterior.porch.center,
    width: model.exterior.porch.width,
    height: model.exterior.porch.thickness,
    depth: model.exterior.porch.depth,
    y: model.exterior.porch.elevation + model.exterior.porch.thickness / 2,
    category: 'porch',
  }, ctx);
  for (const side of [-1, 1]) {
    addBox(group, {
      center: [model.exterior.porch.center[0] + side * (model.exterior.porch.width / 2 - 1), model.exterior.porch.center[1] - 1],
      width: 0.6,
      height: 8,
      depth: 0.6,
      y: model.exterior.porch.elevation + 4,
      category: 'porch',
    }, ctx);
  }
}

function buildModelMeshes(root, model, ctx, roofStyle) {
  addBox(root, {
    center: model.site.center,
    width: model.site.width + 24,
    height: 0.2,
    depth: model.site.length + 24,
    y: model.site.groundY,
    category: 'ground',
    receiveShadow: true,
  }, ctx);

  const levelGroups = new Map();
  for (const level of model.levels) {
    const group = new THREE.Group();
    group.userData.levelId = level.levelId;
    root.add(group);
    levelGroups.set(level.levelId, group);
  }

  for (const slab of model.slabs) {
    addPolygon(levelGroups.get(slab.levelId) || root, slab.polygon, {
      y: slab.elevation - slab.thickness,
      thickness: slab.thickness,
      category: 'slab',
      levelId: slab.levelId,
      castShadow: true,
    }, ctx);
  }
  for (const ceiling of model.ceilings) {
    const level = model.levels.find((candidate) => candidate.levelId === ceiling.levelId);
    addPolygon(levelGroups.get(ceiling.levelId) || root, ceiling.polygon, {
      y: level ? level.ceilingY : ceiling.elevation,
      thickness: ceiling.thickness,
      category: 'ceiling',
      levelId: ceiling.levelId,
    }, ctx);
  }

  for (const segment of model.wallSegments) {
    const level = model.levels.find((candidate) => candidate.levelId === segment.levelId);
    if (!level) continue;
    addBox(levelGroups.get(level.levelId), {
      center: segment.center,
      width: segment.length,
      height: segment.height,
      depth: model.walls.find((wall) => wall.id === segment.wallId)?.thickness || 0.75,
      y: level.elevation + (segment.bottom + segment.top) / 2,
      angle: segment.angle,
      category: segment.wallType === 'exterior' || segment.wallType === 'boundary' ? 'exterior' : 'interior',
      levelId: level.levelId,
    }, ctx);
  }

  for (const opening of model.openings) {
    const level = model.levels.find((candidate) => candidate.levelId === opening.levelId);
    const wall = model.walls.find((candidate) => candidate.id === opening.wallId);
    if (!level || !wall) continue;
    buildOpeningFrames(levelGroups.get(level.levelId), model, level, wall, opening, ctx);
  }

  for (const stair of model.stairs) {
    const group = levelGroups.get(stair.levelId) || root;
    for (const step of stair.steps) {
      addBox(group, {
        center: step.center,
        width: step.width,
        height: 0.3,
        depth: step.depth,
        y: step.elevation + 0.15,
        angle: step.angle,
        category: 'slab',
        levelId: stair.levelId,
      }, ctx);
    }
  }

  for (const room of model.rooms) {
    addPolygon(levelGroups.get(room.levelId) || root, room.polygon, {
      y: room.elevation + 0.03,
      category: 'room_tint',
      levelId: room.levelId,
      materialOptions: { color: room.color || '#93c5fd', transparent: true, opacity: 0.22, roughness: 0.9 },
    }, ctx);
  }

  for (const item of model.furniture) {
    const level = model.levels.find((candidate) => candidate.levelId === item.levelId);
    if (!level) continue;
    addBox(levelGroups.get(item.levelId), {
      center: item.center,
      width: item.width,
      height: item.height,
      depth: item.depth,
      y: level.elevation + 0.3 + item.height / 2,
      category: 'furniture',
      levelId: item.levelId,
    }, ctx);
  }

  buildRoof(root, model, ctx, roofStyle);
  buildExterior(root, model, ctx);
}

export default function Model3DView({ cbm, activeLevelId = null, onClose, isFloating = true }) {
  const containerRef = useRef(null);
  const threeSceneRef = useRef(null);
  const rendererRef = useRef(null);
  const cameraRef = useRef(null);
  const controlsRef = useRef(null);
  const rootRef = useRef(null);
  const materialsRef = useRef(new Map());
  const categoryObjectsRef = useRef(new Map());
  const lightsRef = useRef(null);
  const [showPanel, setShowPanel] = useState(false);
  const [viewMode, setViewMode] = useState('complete');
  const [levelMode, setLevelMode] = useState('all');
  const [lighting, setLighting] = useState(72);
  const [customization, setCustomization] = useState({
    exteriorColor: '#e7e5e4',
    interiorColor: '#f8fafc',
    roofColor: '#475569',
    doorColor: '#78350f',
    windowColor: '#93c5fd',
    roofStyle: 'original',
    doorStyle: 'modern',
    windowStyle: 'sliding',
    showFurniture: true,
    showRoomTints: false,
  });

  const derived = useMemo(() => {
    try {
      return { model: buildCbmScene(cbm), error: null };
    } catch (error) {
      return { model: null, error: error instanceof Error ? error.message : String(error) };
    }
  }, [cbm]);
  const model = derived.model;

  const fitCamera = useCallback(() => {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    const root = rootRef.current;
    if (!camera || !controls || !root) return;
    const box = new THREE.Box3().setFromObject(root);
    if (box.isEmpty()) return;
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    const extent = Math.max(size.x, size.y, size.z, 20);
    camera.position.set(center.x + extent * 0.82, center.y + extent * 0.62, center.z + extent * 0.95);
    camera.near = 0.1;
    camera.far = Math.max(extent * 20, 400);
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.minDistance = Math.max(extent * 0.05, 3);
    controls.maxDistance = extent * 8;
    controls.update();
  }, []);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    } catch {
      return undefined;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(container.clientWidth || 1, container.clientHeight || 1);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.domElement.tabIndex = 0;
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#0f172a');
    scene.fog = new THREE.Fog('#0f172a', 180, 420);
    const camera = new THREE.PerspectiveCamera(45, (container.clientWidth || 1) / (container.clientHeight || 1), 0.1, 500);
    camera.position.set(70, 60, 90);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.screenSpacePanning = true;
    controls.maxPolarAngle = Math.PI / 2.02;

    const ambient = new THREE.AmbientLight('#ffffff', 0.8);
    const directional = new THREE.DirectionalLight('#ffffff', 1.5);
    directional.position.set(60, 110, 40);
    directional.castShadow = true;
    directional.shadow.mapSize.set(2048, 2048);
    directional.shadow.camera.left = -130;
    directional.shadow.camera.right = 130;
    directional.shadow.camera.top = 130;
    directional.shadow.camera.bottom = -130;
    const fill = new THREE.HemisphereLight('#dbeafe', '#334155', 0.5);
    scene.add(ambient, directional, fill);
    lightsRef.current = { ambient, directional, fill, base: { ambient: 0.8, directional: 1.5, fill: 0.5 } };

    threeSceneRef.current = scene;
    rendererRef.current = renderer;
    cameraRef.current = camera;
    controlsRef.current = controls;

    let frame = 0;
    const animate = () => {
      frame = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const resize = () => {
      const width = container.clientWidth || 1;
      const height = container.clientHeight || 1;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null;
    observer?.observe(container);
    window.addEventListener('resize', resize);

    const handleKeyDown = (event) => {
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      const offset = camera.position.clone().sub(controls.target);
      const spherical = new THREE.Spherical().setFromVector3(offset);
      if (event.key === 'ArrowLeft') spherical.theta -= 0.12;
      if (event.key === 'ArrowRight') spherical.theta += 0.12;
      if (event.key === 'ArrowUp') spherical.radius *= 0.92;
      if (event.key === 'ArrowDown') spherical.radius *= 1.08;
      spherical.radius = THREE.MathUtils.clamp(spherical.radius, controls.minDistance, controls.maxDistance);
      camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(spherical));
      controls.update();
    };
    renderer.domElement.addEventListener('keydown', handleKeyDown);

    return () => {
      cancelAnimationFrame(frame);
      observer?.disconnect();
      window.removeEventListener('resize', resize);
      renderer.domElement.removeEventListener('keydown', handleKeyDown);
      controls.dispose();
      disposeObject3D(scene);
      renderer.dispose();
      if (renderer.domElement.parentNode === container) container.removeChild(renderer.domElement);
      threeSceneRef.current = null;
      rendererRef.current = null;
      cameraRef.current = null;
      controlsRef.current = null;
      rootRef.current = null;
      lightsRef.current = null;
    };
  }, []);

  useEffect(() => {
    const scene = threeSceneRef.current;
    if (!scene || !model) return;
    if (rootRef.current) {
      scene.remove(rootRef.current);
      disposeObject3D(rootRef.current);
    }
    const root = new THREE.Group();
    const ctx = {
      materialCache: new Map(),
      materials: new Map(),
      categoryObjects: new Map(),
    };
    buildModelMeshes(root, model, ctx, customization.roofStyle);
    scene.add(root);
    rootRef.current = root;
    materialsRef.current = ctx.materials;
    categoryObjectsRef.current = ctx.categoryObjects;
    fitCamera();
  }, [model, fitCamera, customization.roofStyle]);

  useEffect(() => {
    const root = rootRef.current;
    if (!root || !model) return;
    const active = model.levels.find((level) => level.levelId === activeLevelId) || model.levels[0];
    const visibleIds = new Set();
    if (levelMode === 'active' && active) visibleIds.add(active.levelId);
    else if (levelMode === 'ground') model.levels.filter((level) => level.index === 0).forEach((level) => visibleIds.add(level.levelId));
    else if (levelMode === 'upper') model.levels.filter((level) => level.index > 0).forEach((level) => visibleIds.add(level.levelId));
    else model.levels.forEach((level) => visibleIds.add(level.levelId));

    root.traverse((object) => {
      const levelId = object.userData?.levelId;
      if (levelId) object.visible = visibleIds.has(levelId);
    });

    const hiddenCategories = new Set();
    if (viewMode === 'exterior') ['interior', 'furniture', 'room_tint', 'ceiling'].forEach((category) => hiddenCategories.add(category));
    if (viewMode === 'interior') ['roof', 'parapet'].forEach((category) => hiddenCategories.add(category));
    if (!customization.showFurniture) hiddenCategories.add('furniture');
    if (!customization.showRoomTints) hiddenCategories.add('room_tint');
    for (const [category, objects] of categoryObjectsRef.current.entries()) {
      for (const object of objects) {
        if (object.userData?.levelId && !visibleIds.has(object.userData.levelId)) continue;
        object.visible = !hiddenCategories.has(category);
      }
    }
  }, [model, levelMode, activeLevelId, viewMode, customization.showFurniture, customization.showRoomTints]);

  useEffect(() => {
    const colors = {
      exterior: customization.exteriorColor,
      interior: customization.interiorColor,
      roof: customization.roofColor,
      door: customization.doorColor,
      window: customization.windowColor,
    };
    for (const [category, materials] of materialsRef.current.entries()) {
      if (!colors[category]) continue;
      for (const material of materials) material.color.set(colors[category]);
    }
  }, [customization.exteriorColor, customization.interiorColor, customization.roofColor, customization.doorColor, customization.windowColor]);

  useEffect(() => {
    const lights = lightsRef.current;
    if (!lights) return;
    const factor = lighting / 100;
    lights.ambient.intensity = lights.base.ambient * factor;
    lights.directional.intensity = lights.base.directional * factor;
    lights.fill.intensity = lights.base.fill * factor;
  }, [lighting]);

  const updateCustomization = useCallback((patch) => {
    setCustomization((current) => ({ ...current, ...patch }));
  }, []);

  return (
    <div className={`relative bg-slate-900 rounded-2xl shadow-2xl border border-slate-700 overflow-hidden flex flex-col ${
      isFloating ? 'absolute bottom-6 right-6 w-[560px] h-[460px] z-40' : 'w-full h-full'
    }`}>
      <div className="h-10 bg-gradient-to-r from-slate-800 to-slate-900 px-3 flex items-center justify-between border-b border-slate-700 select-none z-10">
        <div className="flex items-center gap-2 min-w-0">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0" />
          <span className="text-xs font-bold text-white tracking-wider truncate">CBM 3D VIEW — NAKSHAI</span>
        </div>
        <div className="flex items-center gap-1">
          <button onClick={() => setShowPanel(!showPanel)} className="p-1.5 text-slate-400 hover:text-white rounded transition" title="Customization">
            <Palette className="w-3.5 h-3.5" />
          </button>
          <button onClick={fitCamera} className="p-1.5 text-slate-400 hover:text-white rounded transition" title="Fit view">
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
          {onClose && (
            <button onClick={onClose} className="p-1.5 text-slate-400 hover:text-red-400 rounded transition" title="Close">
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      <div className="flex items-center gap-2 px-2 py-1.5 bg-slate-800/80 border-b border-slate-700 text-[9px] z-10 flex-wrap">
        <span className="flex items-center gap-1 text-slate-400 font-semibold"><Eye className="w-3 h-3" /> View</span>
        {VIEW_MODES.map((item) => (
          <button
            key={item.id}
            onClick={() => setViewMode(item.id)}
            className={`px-2 py-0.5 rounded ${viewMode === item.id ? 'bg-blue-600 text-white' : 'bg-slate-700 text-slate-300 hover:bg-slate-600'}`}
          >
            {item.label}
          </button>
        ))}
        <span className="flex items-center gap-1 text-slate-400 font-semibold ml-1"><Layers className="w-3 h-3" /> Levels</span>
        {LEVEL_MODES.map((item) => (
          <button
            key={item.id}
            onClick={() => setLevelMode(item.id)}
            className={`px-2 py-0.5 rounded ${levelMode === item.id ? 'bg-emerald-600 text-white' : 'bg-slate-700 text-slate-300 hover:bg-slate-600'}`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="relative flex-1">
        <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing outline-none" />

        {derived.error && (
          <div className="absolute inset-0 bg-slate-900/95 flex flex-col items-center justify-center gap-2 text-center px-6 z-30">
            <AlertTriangle className="w-7 h-7 text-amber-400" />
            <p className="text-sm font-bold text-white">3D scene unavailable</p>
            <p className="text-xs text-slate-300 max-w-sm">{derived.error}</p>
          </div>
        )}

        {showPanel && (
          <div className="absolute top-2 right-2 w-56 bg-white/95 backdrop-blur-md rounded-xl shadow-2xl border border-slate-200 overflow-hidden z-20">
            <div className="px-2.5 py-2 bg-gradient-to-r from-blue-600 to-blue-700 text-white flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <PaintBucket className="w-3.5 h-3.5" />
                <span className="text-xs font-bold">Customize</span>
              </div>
              <button onClick={() => setShowPanel(false)} className="p-0.5 hover:bg-white/20 rounded">
                <ChevronRight className="w-3 h-3" />
              </button>
            </div>
            <div className="p-2.5 space-y-2.5 max-h-[320px] overflow-y-auto">
              <div>
                <p className="text-[10px] font-semibold text-slate-700 mb-1.5 flex items-center gap-1"><Home className="w-3 h-3" /> Exterior Color</p>
                <div className="grid grid-cols-6 gap-1">
                  {COLOR_OPTIONS.map((option) => (
                    <button
                      key={option.value}
                      onClick={() => updateCustomization({ exteriorColor: option.value })}
                      className={`w-6 h-6 rounded-full border-2 ${customization.exteriorColor === option.value ? 'border-blue-600 scale-110' : 'border-slate-300'} shadow-sm transition`}
                      style={{ backgroundColor: option.value }}
                      title={option.name}
                    />
                  ))}
                </div>
              </div>
              <div>
                <p className="text-[10px] font-semibold text-slate-700 mb-1.5 flex items-center gap-1"><Sun className="w-3 h-3" /> Lighting {lighting}%</p>
                <input
                  type="range"
                  min="25"
                  max="100"
                  value={lighting}
                  onChange={(event) => setLighting(Number(event.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>
              <div>
                <p className="text-[10px] font-semibold text-slate-700 mb-1.5">Roof Style</p>
                <select
                  value={customization.roofStyle}
                  onChange={(event) => updateCustomization({ roofStyle: event.target.value })}
                  className="w-full text-[10px] px-1.5 py-1 border border-slate-200 rounded"
                >
                  <option value="original">As per CBM</option>
                  <option value="flat_parapet">Flat + Parapet</option>
                  <option value="gable">Gable</option>
                  <option value="hip">Hip</option>
                  <option value="dome">Dome</option>
                </select>
              </div>
              <div>
                <p className="text-[10px] font-semibold text-slate-700 mb-1.5 flex items-center gap-1"><DoorOpen className="w-3 h-3" /> Door Finish</p>
                <select
                  value={customization.doorStyle}
                  onChange={(event) => updateCustomization({ doorStyle: event.target.value })}
                  className="w-full text-[10px] px-1.5 py-1 border border-slate-200 rounded"
                >
                  <option value="modern">Modern Panel</option>
                  <option value="classic">Classic Wooden</option>
                  <option value="glass">Glass</option>
                </select>
              </div>
              <div>
                <p className="text-[10px] font-semibold text-slate-700 mb-1.5 flex items-center gap-1"><Columns className="w-3 h-3" /> Window Finish</p>
                <select
                  value={customization.windowStyle}
                  onChange={(event) => updateCustomization({ windowStyle: event.target.value })}
                  className="w-full text-[10px] px-1.5 py-1 border border-slate-200 rounded"
                >
                  <option value="sliding">Sliding</option>
                  <option value="casement">Casement</option>
                  <option value="bay">Bay</option>
                </select>
              </div>
              <label className="flex items-center gap-2 text-[10px] text-slate-700">
                <input type="checkbox" checked={customization.showFurniture} onChange={(event) => updateCustomization({ showFurniture: event.target.checked })} />
                Show furniture
              </label>
              <label className="flex items-center gap-2 text-[10px] text-slate-700">
                <input type="checkbox" checked={customization.showRoomTints} onChange={(event) => updateCustomization({ showRoomTints: event.target.checked })} />
                Show room tint overlay
              </label>
            </div>
          </div>
        )}
      </div>

      <div className="absolute bottom-2 left-2 right-2 bg-slate-800/90 backdrop-blur-md px-2.5 py-1 rounded-lg border border-slate-600 flex items-center justify-between gap-2 text-[9px] text-slate-300 pointer-events-none">
        <span>Drag: rotate · Scroll: zoom · Right drag: pan · Arrows: navigate</span>
        <span className="font-semibold text-emerald-400 whitespace-nowrap">
          CBM synced · {model ? `${model.counts.walls}W / ${model.counts.openings}O / ${model.counts.levels}L` : 'no model'}
        </span>
      </div>
    </div>
  );
}
