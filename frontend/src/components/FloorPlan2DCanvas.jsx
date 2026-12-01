import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  AppWindow,
  CheckCircle2,
  Crosshair,
  DoorOpen,
  Grid3X3,
  Hand,
  Layers,
  Minus,
  MousePointer2,
  Redo2,
  Ruler,
  Save,
  Square,
  Trash2,
  Undo2,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';

import {
  buildableBounds,
  createOpening,
  createRoom,
  createWall,
  defaultLevelId,
  deleteOpening,
  deleteRoom,
  deleteWall,
  levelOpenings,
  levelRooms,
  levelWalls,
  moveRoom,
  moveWall,
  polygonBounds,
  resizeRoom,
  resizeWallEndpoint,
  snapCoordinate,
  snapPointToModel,
  sortedLevels,
  updateOpening,
  updateRoom,
  updateWall,
  wallGeometryInfo,
  wallLength,
} from '../lib/cbmEditor';

const SCALE = 12;
const MIN_DIMENSION = 2;

function numberValue(value, fallback = 0) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function toScreen(point, plotLength) {
  return [numberValue(point[0]) * SCALE, (plotLength - numberValue(point[1])) * SCALE];
}

function pointsAttribute(points, plotLength) {
  return points.map((point) => toScreen(point, plotLength).join(',')).join(' ');
}

function roomCenter(room, plotLength) {
  const bounds = polygonBounds(room.polygon);
  if (!bounds) return [0, 0];
  return [((bounds.minX + bounds.maxX) / 2) * SCALE, (plotLength - (bounds.minY + bounds.maxY) / 2) * SCALE];
}

function wallGaps(wall, openings) {
  const info = wallGeometryInfo(wall);
  if (!info) return [];
  const spans = openings
    .filter((opening) => opening.wall_id === wall.id)
    .map((opening) => {
      const start = info.start + numberValue(opening.offset_from_start);
      return { start, end: start + numberValue(opening.width) };
    })
    .sort((first, second) => first.start - second.start);
  const segments = [];
  let cursor = info.start;
  for (const span of spans) {
    if (span.start > cursor + 0.01) segments.push([cursor, Math.min(span.start, info.end)]);
    cursor = Math.max(cursor, span.end);
  }
  if (cursor < info.end - 0.01) segments.push([cursor, info.end]);
  return segments;
}

function openingGeometry(opening, walls, plotLength, plotWidth) {
  const wall = walls.find((candidate) => candidate.id === opening.wall_id);
  if (!wall) return null;
  const info = wallGeometryInfo(wall);
  if (!info) return null;
  const start = info.start + numberValue(opening.offset_from_start);
  const end = start + numberValue(opening.width);
  const first = info.orientation === 'horizontal' ? toScreen([start, info.line], plotLength) : toScreen([info.line, start], plotLength);
  const second = info.orientation === 'horizontal' ? toScreen([end, info.line], plotLength) : toScreen([info.line, end], plotLength);
  const outward = info.orientation === 'horizontal' ? (info.line > plotLength / 2 ? -1 : 1) : (info.line > plotWidth / 2 ? 1 : -1);
  return { info, first, second, outward, wall };
}

function wallAtPoint(walls, point, tolerance = 0.85) {
  for (const wall of walls) {
    const info = wallGeometryInfo(wall);
    if (!info) continue;
    const coordinate = info.orientation === 'horizontal' ? point[0] : point[1];
    const line = info.orientation === 'horizontal' ? point[1] : point[0];
    if (Math.abs(line - info.line) <= tolerance && coordinate >= info.start - tolerance && coordinate <= info.end + tolerance) {
      return wall;
    }
  }
  return null;
}

function Field({ label, children }) {
  return (
    <label className="block">
      <span className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500 mb-1">{label}</span>
      {children}
    </label>
  );
}

function TextField({ label, value, onCommit }) {
  const [draft, setDraft] = useState(String(value ?? ''));
  useEffect(() => setDraft(String(value ?? '')), [value]);
  const publish = () => {
    if (draft !== String(value ?? '')) onCommit(draft);
  };
  return (
    <Field label={label}>
      <input
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onBlur={publish}
        onKeyDown={(event) => {
          if (event.key === 'Enter') {
            event.preventDefault();
            publish();
          }
        }}
        className="w-full rounded-md border border-slate-200 bg-white px-2 py-1.5 text-xs font-semibold text-slate-800 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
      />
    </Field>
  );
}

function NumberInput({ label, value, min, step = 0.5, onCommit }) {
  const [draft, setDraft] = useState(String(value ?? 0));
  useEffect(() => setDraft(String(value ?? 0)), [value]);
  const publish = () => {
    const next = numberValue(draft, value);
    if (Number.isFinite(next) && next !== numberValue(value) && next >= (min ?? -Infinity)) onCommit(next);
    else setDraft(String(value ?? 0));
  };
  return (
    <Field label={label}>
      <input
        type="number"
        value={draft}
        min={min}
        step={step}
        onChange={(event) => setDraft(event.target.value)}
        onBlur={publish}
        onKeyDown={(event) => {
          if (event.key === 'Enter') {
            event.preventDefault();
            publish();
          }
        }}
        className="w-full rounded-md border border-slate-200 bg-white px-2 py-1.5 text-xs font-semibold text-slate-800 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
      />
    </Field>
  );
}

export default function FloorPlan2DCanvas({
  cbm,
  selection,
  setSelection,
  validation,
  dirty,
  saveState,
  onCommit,
  onUndo,
  onRedo,
  canUndo,
  canRedo,
  onSave,
  bylawsReport,
  activeLevelId: activeLevelIdProp = null,
  onActiveLevelChange,
}) {
  const svgRef = useRef(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 72, y: 64 });
  const [mode, setMode] = useState('select');
  const [internalActiveLevelId, setInternalActiveLevelId] = useState(() => defaultLevelId(cbm));
  const activeLevelId = activeLevelIdProp || internalActiveLevelId;
  const setActiveLevelId = useCallback((levelId) => {
    setInternalActiveLevelId(levelId);
    onActiveLevelChange?.(levelId);
  }, [onActiveLevelChange]);
  const [interaction, setInteraction] = useState(null);
  const [previewResult, setPreviewResult] = useState(null);
  const [previewBounds, setPreviewBounds] = useState(null);
  const [wallStart, setWallStart] = useState(null);
  const [hover, setHover] = useState(null);
  const [showProperties, setShowProperties] = useState(true);

  const levels = useMemo(() => sortedLevels(cbm), [cbm]);
  const currentLevelId = levels.some((level) => level.level_id === activeLevelId) ? activeLevelId : defaultLevelId(cbm);
  const source = previewResult?.cbm || cbm;
  const plotLength = numberValue(source?.site?.plot_length, 60);
  const plotWidth = numberValue(source?.site?.plot_width, 50);
  const rooms = useMemo(() => levelRooms(source, currentLevelId), [source, currentLevelId]);
  const walls = useMemo(() => levelWalls(source, currentLevelId), [source, currentLevelId]);
  const openings = useMemo(() => levelOpenings(source, currentLevelId), [source, currentLevelId]);
  const stairs = useMemo(() => (source?.stairs || []).filter((stair) => stair.level_id === currentLevelId), [source, currentLevelId]);
  const buildable = useMemo(() => buildableBounds(source), [source]);

  const modelPoint = useCallback((event) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return [0, 0];
    const screenX = (event.clientX - rect.left - pan.x) / zoom;
    const screenY = (event.clientY - rect.top - pan.y) / zoom;
    return [screenX / SCALE, plotLength - screenY / SCALE];
  }, [pan, zoom, plotLength]);

  const select = useCallback((kind, id) => setSelection({ kind, id }), [setSelection]);

  const startInteraction = useCallback((event, data) => {
    event.stopPropagation();
    event.currentTarget.setPointerCapture?.(event.pointerId);
    setInteraction({ ...data, start: modelPoint(event) });
  }, [modelPoint]);

  const computeInteraction = useCallback((event, data) => {
    if (data.type === 'pan') {
      return null;
    }
    if (data.type === 'room') {
      const point = modelPoint(event);
      const deltaX = snapCoordinate(point[0] - data.start[0]);
      const deltaY = snapCoordinate(point[1] - data.start[1]);
      return moveRoom(data.original, data.id, deltaX, deltaY);
    }
    if (data.type === 'resize') {
      const point = modelPoint(event);
      const bounds = polygonBounds(data.originalRoom.polygon);
      const x = snapCoordinate(point[0]);
      const y = snapCoordinate(point[1]);
      let next = { ...bounds };
      if (data.corner.includes('w')) next.minX = x;
      if (data.corner.includes('e')) next.maxX = x;
      if (data.corner.includes('n')) next.maxY = y;
      if (data.corner.includes('s')) next.minY = y;
      if (next.maxX - next.minX < MIN_DIMENSION || next.maxY - next.minY < MIN_DIMENSION) return null;
      return resizeRoom(data.original, data.id, next);
    }
    if (data.type === 'wall') {
      const point = modelPoint(event);
      const delta = snapCoordinate(data.orientation === 'vertical' ? point[0] - data.start[0] : point[1] - data.start[1]);
      return moveWall(data.original, data.id, data.orientation === 'vertical' ? delta : 0, data.orientation === 'horizontal' ? delta : 0);
    }
    if (data.type === 'wallEndpoint') {
      return resizeWallEndpoint(data.original, data.id, data.endpoint, modelPoint(event));
    }
    if (data.type === 'opening') {
      const point = modelPoint(event);
      const delta = snapCoordinate(data.orientation === 'horizontal' ? point[0] - data.start[0] : point[1] - data.start[1]);
      return updateOpening(data.original, data.id, { offset: data.offset + delta });
    }
    if (data.type === 'roomDraw') {
      const point = modelPoint(event);
      setPreviewBounds({
        minX: Math.min(data.start[0], point[0]),
        minY: Math.min(data.start[1], point[1]),
        maxX: Math.max(data.start[0], point[0]),
        maxY: Math.max(data.start[1], point[1]),
      });
      return null;
    }
    return null;
  }, [modelPoint]);

  const handlePointerMove = (event) => {
    if (!interaction) return;
    if (interaction.type === 'pan') {
      setPan({ x: event.clientX - interaction.originX, y: event.clientY - interaction.originY });
      return;
    }
    try {
      const result = computeInteraction(event, interaction);
      setPreviewResult(result);
    } catch {
      setPreviewResult(null);
    }
  };

  const handlePointerUp = (event) => {
    if (!interaction) return;
    if (interaction.type === 'pan') {
      setInteraction(null);
      return;
    }
    if (interaction.type === 'roomDraw') {
      const point = modelPoint(event);
      const bounds = {
        minX: Math.min(interaction.start[0], point[0]),
        minY: Math.min(interaction.start[1], point[1]),
        maxX: Math.max(interaction.start[0], point[0]),
        maxY: Math.max(interaction.start[1], point[1]),
      };
      setPreviewBounds(null);
      if (bounds.maxX - bounds.minX >= MIN_DIMENSION && bounds.maxY - bounds.minY >= MIN_DIMENSION) {
        onCommit(() => createRoom(cbm, { levelId: currentLevelId, name: 'New Room', roomType: 'generic', bounds }))
          .then((result) => {
            if (result?.ok && result.cbm) {
              const created = result.cbm.rooms[result.cbm.rooms.length - 1];
              if (created) select('room', created.id);
            }
          });
      }
    } else if (previewResult) {
      const result = previewResult;
      onCommit(() => result);
    }
    setInteraction(null);
    setPreviewResult(null);
  };

  const handleCanvasPointerDown = (event) => {
    if (event.button === 1 || mode === 'pan') {
      setInteraction({ type: 'pan', originX: event.clientX - pan.x, originY: event.clientY - pan.y });
      return;
    }
    const point = modelPoint(event);
    if (mode === 'room') {
      startInteraction(event, { type: 'roomDraw', start: point });
      return;
    }
    if (mode === 'wall') {
      if (!wallStart) {
        setWallStart(snapPointToModel(cbm, currentLevelId, point));
      } else {
        const start = wallStart;
        const end = snapPointToModel(cbm, currentLevelId, point);
        setWallStart(null);
        onCommit(() => createWall(cbm, { levelId: currentLevelId, roomId: selection?.kind === 'room' ? selection.id : null, start, end }));
      }
      return;
    }
    if (mode === 'door' || mode === 'window') {
      const host = wallAtPoint(walls, point, 1.1);
      if (!host) return;
      onCommit(() => createOpening(cbm, { levelId: currentLevelId, wallId: host.id, openingType: mode }))
        .then((result) => {
          if (result?.ok && result.cbm) {
            const created = result.cbm.openings[result.cbm.openings.length - 1];
            if (created) select('opening', created.id);
          }
        });
      return;
    }
    setSelection(null);
  };

  const deleteSelected = useCallback(() => {
    if (!selection) return;
    if (selection.kind === 'room') {
      if (!window.confirm('Delete this room? Dependent openings and stair relationships will be cleaned up.')) return;
      onCommit(() => deleteRoom(cbm, selection.id)).then((result) => {
        if (result?.ok) setSelection(null);
      });
      return;
    }
    if (selection.kind === 'opening') {
      onCommit(() => deleteOpening(cbm, selection.id)).then((result) => {
        if (result?.ok) setSelection(null);
      });
      return;
    }
    if (selection.kind === 'wall') {
      onCommit(() => deleteWall(cbm, selection.id)).then((result) => {
        if (result?.ok) setSelection(null);
      });
    }
  }, [selection, cbm, onCommit, setSelection]);

  useEffect(() => {
    const handler = (event) => {
      const tag = event.target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || event.target?.isContentEditable) return;
      if (event.key === 'Escape') {
        setSelection(null);
        setWallStart(null);
        setMode('select');
        setPreviewResult(null);
      }
      if (event.key === 'Delete' || event.key === 'Backspace') {
        event.preventDefault();
        deleteSelected();
      }
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
        event.preventDefault();
        if (event.shiftKey) onRedo();
        else onUndo();
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [deleteSelected, onRedo, onUndo, setSelection]);

  const renderRoom = useCallback((room) => {
    const bounds = polygonBounds(room.polygon);
    if (!bounds) return null;
    const center = roomCenter(room, plotLength);
    const selected = selection?.kind === 'room' && selection.id === room.id;
    const hovered = hover?.kind === 'room' && hover.id === room.id;
    const isStair = room.room_type === 'staircase' || /stair/i.test(room.name);
    const fill = selected ? 'rgba(37,99,235,0.22)' : hovered ? 'rgba(56,189,248,0.14)' : isStair ? 'rgba(71,85,105,0.4)' : 'rgba(15,23,42,0.88)';
    return (
      <g key={room.id}>
        <polygon
          points={pointsAttribute(room.polygon, plotLength)}
          fill={fill}
          stroke={selected ? '#60a5fa' : '#38bdf8'}
          strokeWidth={selected ? 3 : 1.6}
          onPointerDown={(event) => {
            if (mode !== 'select') return;
            select('room', room.id);
            startInteraction(event, { type: 'room', id: room.id, original: cbm });
          }}
          onPointerEnter={() => setHover({ kind: 'room', id: room.id })}
          onPointerLeave={() => setHover(null)}
          className="cursor-move"
        />
        {isStair && (
          <g className="pointer-events-none" opacity="0.55">
            {Array.from({ length: 7 }, (_, index) => {
              const x = bounds.minX * SCALE + 6 + index * ((bounds.width * SCALE - 12) / 7);
              return <line key={index} x1={x} y1={(plotLength - bounds.maxY) * SCALE + 8} x2={x} y2={(plotLength - bounds.minY) * SCALE - 8} stroke="#94a3b8" strokeWidth="1.5" />;
            })}
          </g>
        )}
        <text x={center[0]} y={center[1] - 6} textAnchor="middle" className="pointer-events-none select-none" fill="#f8fafc" fontSize={Math.max(8, 10 / Math.max(zoom, 0.7))} fontWeight="700">
          {room.name}
        </text>
        <text x={center[0]} y={center[1] + 9} textAnchor="middle" className="pointer-events-none select-none" fill="#94a3b8" fontSize={Math.max(7, 8.5 / Math.max(zoom, 0.7))} fontWeight="600">
          {numberValue(room.dimensions?.width ?? bounds.width).toFixed(1)}' × {numberValue(room.dimensions?.length ?? bounds.length).toFixed(1)}' · {Math.round(numberValue(room.area_sqft, bounds.width * bounds.length))} sf
        </text>
        {selected && ['nw', 'ne', 'se', 'sw'].map((corner) => {
          const x = corner.includes('w') ? bounds.minX : bounds.maxX;
          const y = corner.includes('n') ? bounds.maxY : bounds.minY;
          const screen = toScreen([x, y], plotLength);
          return (
            <circle
              key={corner}
              cx={screen[0]}
              cy={screen[1]}
              r={4 / zoom}
              fill="#ffffff"
              stroke="#3b82f6"
              strokeWidth={2 / zoom}
              className="cursor-crosshair"
              onPointerDown={(event) => {
                const roomData = { ...room };
                startInteraction(event, { type: 'resize', id: room.id, original: cbm, originalRoom: roomData, corner });
              }}
            />
          );
        })}
      </g>
    );
  }, [cbm, hover, mode, plotLength, select, selection, startInteraction, zoom]);

  const renderWall = useCallback((wall) => {
    const info = wallGeometryInfo(wall);
    if (!info) return null;
    const selected = selection?.kind === 'wall' && selection.id === wall.id;
    const segments = wallGaps(wall, openings);
    const thickness = Math.max(3, numberValue(wall.thickness, 0.75) * SCALE);
    return (
      <g key={wall.id}>
        {segments.map(([start, end], index) => {
          const first = info.orientation === 'horizontal' ? toScreen([start, info.line], plotLength) : toScreen([info.line, start], plotLength);
          const second = info.orientation === 'horizontal' ? toScreen([end, info.line], plotLength) : toScreen([info.line, end], plotLength);
          return (
            <line
              key={`${wall.id}-${index}`}
              x1={first[0]}
              y1={first[1]}
              x2={second[0]}
              y2={second[1]}
              stroke={selected ? '#93c5fd' : '#e2e8f0'}
              strokeWidth={thickness}
              strokeLinecap="butt"
            />
          );
        })}
        <line
          x1={info.orientation === 'horizontal' ? toScreen([info.start, info.line], plotLength)[0] : toScreen([info.line, info.start], plotLength)[0]}
          y1={info.orientation === 'horizontal' ? toScreen([info.start, info.line], plotLength)[1] : toScreen([info.line, info.start], plotLength)[1]}
          x2={info.orientation === 'horizontal' ? toScreen([info.end, info.line], plotLength)[0] : toScreen([info.line, info.end], plotLength)[0]}
          y2={info.orientation === 'horizontal' ? toScreen([info.end, info.line], plotLength)[1] : toScreen([info.line, info.end], plotLength)[1]}
          stroke="transparent"
          strokeWidth={Math.max(thickness, 12 / zoom)}
          className="cursor-pointer"
          onPointerDown={(event) => {
            if (mode !== 'select') return;
            select('wall', wall.id);
            startInteraction(event, { type: 'wall', id: wall.id, orientation: info.orientation, original: cbm });
          }}
          onPointerEnter={() => setHover({ kind: 'wall', id: wall.id })}
          onPointerLeave={() => setHover(null)}
        />
        {selected && [wall.start, wall.end].map((endpoint, index) => {
          const screen = toScreen(endpoint, plotLength);
          return (
            <rect
              key={`${wall.id}-endpoint-${index}`}
              x={screen[0] - 4 / zoom}
              y={screen[1] - 4 / zoom}
              width={8 / zoom}
              height={8 / zoom}
              fill="#ffffff"
              stroke="#3b82f6"
              strokeWidth={2 / zoom}
              className="cursor-crosshair"
              onPointerDown={(event) => startInteraction(event, { type: 'wallEndpoint', id: wall.id, endpoint: index === 0 ? 'start' : 'end', original: cbm })}
            />
          );
        })}
      </g>
    );
  }, [cbm, mode, openings, plotLength, select, selection, startInteraction, zoom]);

  const renderOpening = useCallback((opening) => {
    const geometry = openingGeometry(opening, walls, plotLength, plotWidth);
    if (!geometry) return null;
    const { first, second, info, outward } = geometry;
    const selected = selection?.kind === 'opening' && selection.id === opening.id;
    const isDoor = opening.opening_type === 'door' || opening.opening_type === 'arch';
    const swing = Math.hypot(second[0] - first[0], second[1] - first[1]);
    const arcEndX = info.orientation === 'horizontal' ? first[0] : first[0] + outward * swing;
    const arcEndY = info.orientation === 'horizontal' ? first[1] + outward * swing : first[1];
    return (
      <g key={opening.id}>
        {isDoor ? (
          <>
            <line x1={first[0]} y1={first[1]} x2={second[0]} y2={second[1]} stroke="#0f172a" strokeWidth={Math.max(4, numberValue(opening.width) * 0.6)} />
            <path d={`M ${first[0]} ${first[1]} A ${swing} ${swing} 0 0 ${outward > 0 ? 1 : 0} ${arcEndX} ${arcEndY}`} fill="none" stroke="#f59e0b" strokeWidth={1.4} strokeDasharray="4 3" />
          </>
        ) : (
          <>
            <line x1={first[0]} y1={first[1]} x2={second[0]} y2={second[1]} stroke="#0f172a" strokeWidth={Math.max(5, numberValue(opening.width) * 0.7)} />
            <line x1={first[0]} y1={first[1]} x2={second[0]} y2={second[1]} stroke="#38bdf8" strokeWidth={Math.max(2, 2 / zoom)} />
          </>
        )}
        <line
          x1={first[0]}
          y1={first[1]}
          x2={second[0]}
          y2={second[1]}
          stroke="transparent"
          strokeWidth={Math.max(14, 10 / zoom)}
          className="cursor-pointer"
          onPointerDown={(event) => {
            if (mode !== 'select') return;
            select('opening', opening.id);
            startInteraction(event, { type: 'opening', id: opening.id, orientation: info.orientation, offset: numberValue(opening.offset_from_start), original: cbm });
          }}
          onPointerEnter={() => setHover({ kind: 'opening', id: opening.id })}
          onPointerLeave={() => setHover(null)}
        />
        {selected && <circle cx={(first[0] + second[0]) / 2} cy={(first[1] + second[1]) / 2} r={4 / zoom} fill="#f59e0b" stroke="#ffffff" strokeWidth={1.5 / zoom} />}
      </g>
    );
  }, [cbm, mode, plotLength, plotWidth, select, selection, startInteraction, walls, zoom]);

  const selectedRoom = selection?.kind === 'room' ? rooms.find((room) => room.id === selection.id) || cbm.rooms.find((room) => room.id === selection.id) : null;
  const selectedWall = selection?.kind === 'wall' ? walls.find((wall) => wall.id === selection.id) : null;
  const selectedOpening = selection?.kind === 'opening' ? openings.find((opening) => opening.id === selection.id) : null;
  const selectedStair = selection?.kind === 'stair' ? stairs.find((stair) => stair.id === selection.id) : null;

  const commitRoomPatch = (patch) => onCommit(() => updateRoom(cbm, selectedRoom.id, patch));
  const commitWallPatch = (patch) => onCommit(() => updateWall(cbm, selectedWall.id, patch));
  const commitOpeningPatch = (patch) => onCommit(() => updateOpening(cbm, selectedOpening.id, patch));

  const toolButtons = [
    { id: 'select', label: 'Select', icon: MousePointer2 },
    { id: 'pan', label: 'Pan', icon: Hand },
    { id: 'room', label: 'Draw room', icon: Square },
    { id: 'wall', label: 'Draw wall', icon: Minus },
    { id: 'door', label: 'Add door', icon: DoorOpen },
    { id: 'window', label: 'Add window', icon: AppWindow },
  ];

  const validationTone = validation.status === 'invalid' ? 'border-red-400 bg-red-950/80 text-red-200' : validation.status === 'valid' || validation.status === 'saved' ? 'border-emerald-500/50 bg-emerald-950/70 text-emerald-200' : 'border-slate-700 bg-slate-800/90 text-slate-300';

  return (
    <div className="relative flex-1 h-[calc(100vh-4rem)] min-w-0 overflow-hidden bg-[#0b1329] text-white select-none">
      <div className="absolute top-3 left-3 z-20 flex flex-wrap items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/95 p-1.5 shadow-xl">
        {toolButtons.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            title={label}
            onClick={() => { setMode(id); setWallStart(null); }}
            className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-semibold transition ${mode === id ? 'bg-blue-600 text-white' : 'text-slate-300 hover:bg-slate-800'}`}
          >
            <Icon className="h-3.5 w-3.5" />
            <span className="hidden 2xl:inline">{label}</span>
          </button>
        ))}
        <div className="mx-1 h-6 w-px bg-slate-700" />
        <button type="button" title="Undo (Ctrl+Z)" disabled={!canUndo} onClick={onUndo} className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-30"><Undo2 className="h-4 w-4" /></button>
        <button type="button" title="Redo (Ctrl+Shift+Z)" disabled={!canRedo} onClick={onRedo} className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-30"><Redo2 className="h-4 w-4" /></button>
        <button type="button" title="Save CBM" onClick={onSave} className="flex items-center gap-1 rounded-lg bg-emerald-600/90 px-2 py-1.5 text-[11px] font-semibold text-white hover:bg-emerald-500">
          <Save className="h-3.5 w-3.5" />
          <span className="hidden xl:inline">{dirty ? 'Save' : 'Saved'}</span>
        </button>
      </div>

      <div className="absolute left-3 top-[4.4rem] z-20 flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-900/95 p-1.5 shadow-xl">
        <button type="button" title="Zoom out" onClick={() => setZoom((value) => Math.max(0.4, Number((value - 0.1).toFixed(2))))} className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800"><ZoomOut className="h-4 w-4" /></button>
        <span className="w-12 text-center text-[11px] font-bold text-slate-300">{Math.round(zoom * 100)}%</span>
        <button type="button" title="Zoom in" onClick={() => setZoom((value) => Math.min(2.5, Number((value + 0.1).toFixed(2))))} className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800"><ZoomIn className="h-4 w-4" /></button>
        <button type="button" onClick={() => { setZoom(1); setPan({ x: 72, y: 64 }); }} className="rounded-lg px-2 py-1 text-[11px] font-semibold text-slate-300 hover:bg-slate-800">Reset</button>
      </div>

      <div className="absolute left-3 top-[8.2rem] z-20 flex max-w-[22rem] flex-wrap gap-1 rounded-xl border border-slate-700 bg-slate-900/95 p-1.5 shadow-xl">
        {levels.map((level) => (
          <button
            key={level.level_id}
            type="button"
            onClick={() => { setActiveLevelId(level.level_id); setSelection(null); }}
            className={`rounded-lg px-2 py-1 text-[10px] font-bold uppercase tracking-wide ${level.level_id === currentLevelId ? 'bg-blue-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
          >
            {level.name}
          </button>
        ))}
      </div>

      <div className={`absolute right-3 top-3 z-20 max-w-sm rounded-xl border px-3 py-2 text-[11px] shadow-xl ${validationTone}`}>
        <div className="flex items-center gap-2 font-bold">
          {validation.status === 'invalid' ? <AlertTriangle className="h-3.5 w-3.5" /> : <CheckCircle2 className="h-3.5 w-3.5" />}
          <span>{validation.status === 'invalid' ? 'Edit rejected' : validation.status === 'valid' ? 'CBM validated' : validation.status === 'saved' ? 'CBM saved' : 'CBM editor ready'}</span>
          <span className="ml-2 rounded bg-black/20 px-1.5 py-0.5 text-[9px] uppercase tracking-wide">{saveState || (dirty ? 'unsaved changes' : 'clean')}</span>
        </div>
        {validation.errors?.length > 0 && <ul className="mt-1 max-h-20 list-disc space-y-0.5 overflow-auto pl-4 text-[10px]">{validation.errors.slice(0, 4).map((error) => <li key={error}>{error}</li>)}</ul>}
        {validation.status !== 'invalid' && validation.warnings?.length > 0 && <p className="mt-1 text-[10px] opacity-80">{validation.warnings.length} advisory warning(s)</p>}
      </div>

      {bylawsReport && (
        <div className="absolute bottom-3 left-3 z-20 rounded-lg border border-slate-700 bg-slate-900/95 px-3 py-2 text-[10px] text-slate-300 shadow-xl">
          <span className="font-bold text-white">Bylaws:</span> {bylawsReport.passed ? 'Concept pass' : 'Review required'}
        </div>
      )}

      <svg
        ref={svgRef}
        className={`h-full w-full ${mode === 'pan' ? 'cursor-grab' : mode === 'select' ? 'cursor-default' : 'cursor-crosshair'}`}
        onPointerDown={handleCanvasPointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerLeave={() => { setInteraction(null); setPreviewResult(null); setPreviewBounds(null); }}
        onWheel={(event) => {
          event.preventDefault();
          setZoom((value) => Math.max(0.4, Math.min(2.5, Number((value + (event.deltaY < 0 ? 0.08 : -0.08)).toFixed(2)))));
        }}
      >
        <defs>
          <pattern id="m4-grid" width={SCALE} height={SCALE} patternUnits="userSpaceOnUse">
            <path d={`M ${SCALE} 0 L 0 0 0 ${SCALE}`} fill="none" stroke="rgba(148,163,184,0.12)" strokeWidth="1" />
          </pattern>
          <pattern id="m4-grid-major" width={SCALE * 5} height={SCALE * 5} patternUnits="userSpaceOnUse">
            <path d={`M ${SCALE * 5} 0 L 0 0 0 ${SCALE * 5}`} fill="none" stroke="rgba(148,163,184,0.2)" strokeWidth="1" />
          </pattern>
        </defs>
        <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
          <rect x={0} y={0} width={plotWidth * SCALE} height={plotLength * SCALE} fill="#0b1329" stroke="#3b82f6" strokeWidth={3} />
          <rect x={0} y={0} width={plotWidth * SCALE} height={plotLength * SCALE} fill="url(#m4-grid)" pointerEvents="none" />
          <rect x={0} y={0} width={plotWidth * SCALE} height={plotLength * SCALE} fill="url(#m4-grid-major)" pointerEvents="none" />
          <rect
            x={buildable.minX * SCALE}
            y={(plotLength - buildable.maxY) * SCALE}
            width={Math.max(0, (buildable.maxX - buildable.minX) * SCALE)}
            height={Math.max(0, (buildable.maxY - buildable.minY) * SCALE)}
            fill="rgba(16,185,129,0.04)"
            stroke="#10b981"
            strokeWidth={1.5}
            strokeDasharray="8 5"
            pointerEvents="none"
          />
          <g className="pointer-events-none" stroke="#60a5fa" fill="#93c5fd">
            <line x1={0} y1={-24} x2={plotWidth * SCALE} y2={-24} strokeWidth={1.5} />
            <line x1={0} y1={-29} x2={0} y2={-19} strokeWidth={1.5} />
            <line x1={plotWidth * SCALE} y1={-29} x2={plotWidth * SCALE} y2={-19} strokeWidth={1.5} />
            <text x={(plotWidth * SCALE) / 2} y={-30} textAnchor="middle" fontSize={11} fontWeight="700" stroke="none">{plotWidth.toFixed(1)} FT</text>
            <line x1={-24} y1={0} x2={-24} y2={plotLength * SCALE} strokeWidth={1.5} />
            <line x1={-29} y1={0} x2={-19} y2={0} strokeWidth={1.5} />
            <line x1={-29} y1={plotLength * SCALE} x2={-19} y2={plotLength * SCALE} strokeWidth={1.5} />
            <text x={-31} y={(plotLength * SCALE) / 2} textAnchor="middle" fontSize={11} fontWeight="700" stroke="none" transform={`rotate(-90 -31 ${(plotLength * SCALE) / 2})`}>{plotLength.toFixed(1)} FT</text>
          </g>

          {stairs.map((stair) => {
            const start = toScreen(stair.start_point, plotLength);
            const end = toScreen(stair.end_point, plotLength);
            return (
              <g key={stair.id}>
                <line
                  x1={start[0]}
                  y1={start[1]}
                  x2={end[0]}
                  y2={end[1]}
                  stroke="#fbbf24"
                  strokeWidth={selection?.kind === 'stair' && selection.id === stair.id ? 4 / zoom : 2 / zoom}
                  strokeDasharray="6 4"
                  onPointerDown={(event) => {
                    if (mode === 'select') {
                      event.stopPropagation();
                      select('stair', stair.id);
                    }
                  }}
                />
                <circle cx={end[0]} cy={end[1]} r={3 / zoom} fill="#fbbf24" pointerEvents="none" />
              </g>
            );
          })}

          {rooms.map(renderRoom)}
          {walls.map(renderWall)}
          {openings.map(renderOpening)}

          {previewBounds && (
            <rect
              x={previewBounds.minX * SCALE}
              y={(plotLength - previewBounds.maxY) * SCALE}
              width={(previewBounds.maxX - previewBounds.minX) * SCALE}
              height={(previewBounds.maxY - previewBounds.minY) * SCALE}
              fill="rgba(59,130,246,0.2)"
              stroke="#60a5fa"
              strokeWidth={2}
              strokeDasharray="6 4"
              pointerEvents="none"
            />
          )}
          {wallStart && (() => {
            const screen = toScreen(wallStart, plotLength);
            return <circle cx={screen[0]} cy={screen[1]} r={5 / zoom} fill="#f59e0b" stroke="#ffffff" strokeWidth={2 / zoom} pointerEvents="none" />;
          })()}

          <g transform={`translate(${plotWidth * SCALE - 70}, 44)`} className="pointer-events-none">
            <circle cx={22} cy={22} r={20} fill="#0f172a" stroke="#3b82f6" strokeWidth={2} />
            <polygon points="22,4 17,24 22,19" fill="#38bdf8" />
            <polygon points="22,4 27,24 22,19" fill="#60a5fa" />
            <text x={22} y={38} textAnchor="middle" fill="#ffffff" fontSize={10} fontWeight="800">N</text>
          </g>
          <g transform={`translate(20, ${plotLength * SCALE - 26})`} className="pointer-events-none" fill="#93c5fd">
            <line x1={0} y1={0} x2={SCALE * 10} y2={0} stroke="#93c5fd" strokeWidth={2} />
            <line x1={0} y1={-4} x2={0} y2={4} stroke="#93c5fd" strokeWidth={2} />
            <line x1={SCALE * 10} y1={-4} x2={SCALE * 10} y2={4} stroke="#93c5fd" strokeWidth={2} />
            <text x={SCALE * 5} y={-8} textAnchor="middle" fontSize={10} fontWeight="700">10 FT</text>
          </g>
        </g>
      </svg>

      {showProperties && (
        <aside className="absolute bottom-3 right-3 top-[5.4rem] z-20 w-72 max-w-[calc(100%-1.5rem)] overflow-y-auto rounded-xl border border-slate-700 bg-slate-900/95 p-3 shadow-2xl backdrop-blur">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Ruler className="h-4 w-4 text-blue-400" />
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">Properties</h2>
            </div>
            <button type="button" onClick={() => setShowProperties(false)} className="text-[10px] font-semibold text-slate-400 hover:text-white">Hide</button>
          </div>

          {!selection && (
            <div className="rounded-lg border border-dashed border-slate-700 p-3 text-[11px] leading-relaxed text-slate-400">
              <Crosshair className="mb-2 h-4 w-4 text-slate-500" />
              Select a room, wall, opening, or stair to inspect canonical CBM properties. Drag elements to edit; snapping is set to 1 ft.
            </div>
          )}

          {selectedRoom && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 rounded-lg bg-blue-950/40 p-2 text-[11px] font-bold text-blue-200"><Square className="h-3.5 w-3.5" /> Room · {selectedRoom.id}</div>
              <TextField label="Name" value={selectedRoom.name} onCommit={(name) => commitRoomPatch({ name })} />
              <TextField label="Room type" value={selectedRoom.room_type} onCommit={(roomType) => commitRoomPatch({ roomType })} />
              <NumberInput label="Width (ft)" value={selectedRoom.dimensions?.width ?? polygonBounds(selectedRoom.polygon)?.width} min={MIN_DIMENSION} onCommit={(width) => commitRoomPatch({ width })} />
              <NumberInput label="Length (ft)" value={selectedRoom.dimensions?.length ?? polygonBounds(selectedRoom.polygon)?.length} min={MIN_DIMENSION} onCommit={(length) => commitRoomPatch({ length })} />
              <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400">
                <div className="rounded-lg bg-slate-800 p-2"><span className="block text-slate-500">Area</span><b className="text-slate-200">{Math.round(numberValue(selectedRoom.area_sqft))} sqft</b></div>
                <div className="rounded-lg bg-slate-800 p-2"><span className="block text-slate-500">Level</span><b className="text-slate-200">{levels.find((level) => level.level_id === selectedRoom.level_id)?.name || selectedRoom.level_id}</b></div>
              </div>
              <button type="button" onClick={deleteSelected} className="flex w-full items-center justify-center gap-2 rounded-lg border border-red-500/40 bg-red-950/40 px-2 py-2 text-[11px] font-bold text-red-200 hover:bg-red-900/50"><Trash2 className="h-3.5 w-3.5" /> Delete room</button>
            </div>
          )}

          {selectedWall && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 rounded-lg bg-slate-800 p-2 text-[11px] font-bold text-slate-200"><Minus className="h-3.5 w-3.5 text-blue-400" /> Wall · {selectedWall.id}</div>
              <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400">
                <div className="rounded-lg bg-slate-800 p-2"><span className="block text-slate-500">Length</span><b className="text-slate-200">{wallLength(selectedWall).toFixed(2)} ft</b></div>
                <div className="rounded-lg bg-slate-800 p-2"><span className="block text-slate-500">Shared</span><b className="text-slate-200">{selectedWall.is_shared ? 'Yes' : 'No'}</b></div>
              </div>
              <NumberInput label="Thickness (ft)" value={selectedWall.thickness} min={0.25} step={0.25} onCommit={(thickness) => commitWallPatch({ thickness })} />
              <Field label="Wall type">
                <select value={selectedWall.wall_type} onChange={(event) => commitWallPatch({ wallType: event.target.value })} className="w-full rounded-md border border-slate-200 bg-white px-2 py-1.5 text-xs font-semibold text-slate-800">
                  {['exterior', 'interior', 'partition', 'boundary'].map((value) => <option key={value} value={value}>{value}</option>)}
                </select>
              </Field>
              <p className="text-[10px] leading-relaxed text-slate-400">Drag the wall to move it perpendicular to its axis. Drag the square handles to edit endpoints. Shared walls move with all attached rooms.</p>
              {selectedWall.metadata?.editor_created && <button type="button" onClick={deleteSelected} className="flex w-full items-center justify-center gap-2 rounded-lg border border-red-500/40 bg-red-950/40 px-2 py-2 text-[11px] font-bold text-red-200"><Trash2 className="h-3.5 w-3.5" /> Delete partition</button>}
            </div>
          )}

          {selectedOpening && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 rounded-lg bg-slate-800 p-2 text-[11px] font-bold text-slate-200">{selectedOpening.opening_type === 'door' ? <DoorOpen className="h-3.5 w-3.5 text-amber-400" /> : <AppWindow className="h-3.5 w-3.5 text-sky-400" />} Opening · {selectedOpening.id}</div>
              <Field label="Type">
                <select value={selectedOpening.opening_type} onChange={(event) => commitOpeningPatch({ openingType: event.target.value })} className="w-full rounded-md border border-slate-200 bg-white px-2 py-1.5 text-xs font-semibold text-slate-800">
                  {['door', 'window', 'ventilator', 'arch'].map((value) => <option key={value} value={value}>{value}</option>)}
                </select>
              </Field>
              <NumberInput label="Width (ft)" value={selectedOpening.width} min={0.5} onCommit={(width) => commitOpeningPatch({ width })} />
              <NumberInput label="Height (ft)" value={selectedOpening.height} min={1} onCommit={(height) => commitOpeningPatch({ height })} />
              <NumberInput label="Offset on host wall (ft)" value={selectedOpening.offset_from_start} min={0} onCommit={(offset) => commitOpeningPatch({ offset })} />
              <NumberInput label="Sill height (ft)" value={selectedOpening.sill_height} min={0} onCommit={(sill_height) => commitOpeningPatch({ sill_height })} />
              <div className="rounded-lg bg-slate-800 p-2 text-[10px] text-slate-400"><span className="block text-slate-500">Host wall</span><b className="text-slate-200">{selectedOpening.wall_id}</b></div>
              <button type="button" onClick={deleteSelected} className="flex w-full items-center justify-center gap-2 rounded-lg border border-red-500/40 bg-red-950/40 px-2 py-2 text-[11px] font-bold text-red-200"><Trash2 className="h-3.5 w-3.5" /> Delete opening</button>
            </div>
          )}

          {selectedStair && (
            <div className="space-y-2 text-[11px] text-slate-300">
              <div className="flex items-center gap-2 rounded-lg bg-slate-800 p-2 font-bold"><Layers className="h-3.5 w-3.5 text-amber-400" /> Stair flight</div>
              <div className="rounded-lg bg-slate-800 p-2">From <b>{selectedStair.level_id}</b> to <b>{selectedStair.target_level_id}</b></div>
              <div className="rounded-lg bg-slate-800 p-2">Width <b>{numberValue(selectedStair.width).toFixed(2)} ft</b> · Risers <b>{selectedStair.riser_count}</b></div>
            </div>
          )}

          <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-[10px] text-slate-500">
            <span className="flex items-center gap-1"><Grid3X3 className="h-3 w-3" /> Snap 1 ft</span>
            <span className="flex items-center gap-1"><Layers className="h-3 w-3" /> {levels.length} level(s)</span>
          </div>
        </aside>
      )}
      {!showProperties && (
        <button type="button" onClick={() => setShowProperties(true)} className="absolute bottom-3 right-3 z-20 rounded-lg border border-slate-700 bg-slate-900/95 px-3 py-2 text-[11px] font-bold text-slate-200 shadow-xl">Properties</button>
      )}
    </div>
  );
}
