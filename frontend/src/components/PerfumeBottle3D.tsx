import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import {
  ContactShadows,
  Environment,
  Float,
  Html,
  Lightformer,
  OrbitControls,
} from '@react-three/drei';
import * as THREE from 'three';
import type { Perfume } from '../types';
import {
  BottleBody,
  BottleCap,
  createBottleLabelTexture,
  resolveBottleArchetype,
  resolveBottlePalette,
} from './BottleGeometries';
import { GlbBottleModel } from './GlbBottleModel';
import { RealBottle3DMesh } from './RealBottle3DMesh';
import { SprayMist } from './SprayMist';

type StudioMood = 'studio' | 'golden' | 'night';

const MODEL_STYLE_LABEL: Record<string, string> = {
  malbec: 'Cristal Lapidado',
  egeo: 'Laca Opaca',
  one_million: 'Barra de Ouro',
  '212': 'Cápsula Metálica',
  good_girl: 'Scarpin Laqueado',
  lily: 'Cristal & Pêra',
  luna: 'Vidro Jateado',
  humor: 'Laca Brilhante',
  zaad: 'Cristal & Cromo',
  quasar: 'Vidro Cobalto',
  essencial: 'Cristal & Fosco',
  kaiak: 'Vidro & Polímero',
  floratta: 'Disco & Acrílico',
  eudora: 'Metal Facetado',
  sauvage: 'Vidro Noturno',
  luxo: 'Cristal PBR',
};

const ARCHETYPE_LABEL: Record<string, string> = {
  malbec: 'Silhueta Malbec',
  kaiak: 'Silhueta Esportiva',
  essencial: 'Cristal Arquitetônico',
  libre: 'Alta Costura',
  shalimar: 'Clássico Francês',
  apothecary: 'Frasco Apotecário',
  faceted: 'Cristal Lapidado',
};

/** Sintetiza som realista de borrifada (aerosol) via Web Audio API */
function playSpraySound() {
  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const duration = 0.34;
    const bufferSize = Math.floor(ctx.sampleRate * duration);
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      const attack = Math.min(1, i / (ctx.sampleRate * 0.012));
      const decay = Math.pow(1 - i / bufferSize, 1.65);
      data[i] = (Math.random() * 2 - 1) * attack * decay * 0.32;
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buffer;

    const filter = ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(4800, ctx.currentTime);
    filter.Q.setValueAtTime(0.65, ctx.currentTime);

    noise.connect(filter);
    filter.connect(ctx.destination);
    noise.start();
    noise.onended = () => ctx.close();
  } catch {
    // Silencioso caso o navegador bloqueie áudio
  }
}

/** Notas olfativas orbitando suavemente ao redor do frasco em 3D */
function OrbitingNotes({ notes, accent }: { notes: string[]; accent: string }) {
  const groupRef = useRef<THREE.Group>(null);
  const items = notes.slice(0, 6);

  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.22;
    }
  });

  return (
    <group ref={groupRef}>
      {items.map((note, idx) => {
        const angle = (idx / items.length) * Math.PI * 2;
        const radius = 1.85;
        const y = -0.65 + (idx / Math.max(1, items.length - 1)) * 1.5;
        return (
          <Html
            key={note}
            position={[Math.cos(angle) * radius, y, Math.sin(angle) * radius]}
            center
            distanceFactor={6.5}
          >
            <div
              className="pointer-events-none whitespace-nowrap rounded-full border bg-black/75 px-2.5 py-0.5 text-[10px] font-medium tracking-wide text-stone-100 shadow-lg backdrop-blur-md"
              style={{ borderColor: `${accent}66` }}
            >
              {note}
            </div>
          </Html>
        );
      })}
    </group>
  );
}

/** Pedestal de pedra escura / mármore com anel metálico de boutique */
function LuxuryPedestal({ metal }: { metal: string }) {
  return (
    <group position={[0, -1.78, 0]}>
      <mesh receiveShadow>
        <cylinderGeometry args={[1.65, 1.78, 0.26, 64]} />
        <meshStandardMaterial color="#141210" roughness={0.28} metalness={0.25} />
      </mesh>
      {/* Filete metálico superior */}
      <mesh position={[0, 0.132, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[1.58, 1.64, 64]} />
        <meshStandardMaterial color={metal} metalness={0.95} roughness={0.18} />
      </mesh>
    </group>
  );
}

interface BottleStageProps {
  perfume: Perfume;
  autoRotate: boolean;
  capOpen: boolean;
  sprayCount: number;
  showOrbitNotes: boolean;
  viewMode: 'photo' | 'sculpture';
  onTriggerSpray: () => void;
}

function BottleStage({
  perfume,
  autoRotate,
  capOpen,
  sprayCount,
  showOrbitNotes,
  viewMode,
  onTriggerSpray,
}: BottleStageProps) {
  const groupRef = useRef<THREE.Group>(null);
  const capRef = useRef<THREE.Group>(null);
  const nozzleRef = useRef<THREE.Mesh>(null);
  const pressAnim = useRef(0);
  const alignTimer = useRef(0);

  const archetype = useMemo(() => resolveBottleArchetype(perfume), [perfume]);
  const palette = useMemo(() => resolveBottlePalette(perfume, archetype), [perfume, archetype]);
  const labelTexture = useMemo(
    () =>
      createBottleLabelTexture(
        perfume,
        palette.labelBg,
        palette.labelText,
        perfume.visual.accent
      ),
    [perfume, palette.labelBg, palette.labelText]
  );

  useEffect(() => () => labelTexture.dispose(), [labelTexture]);

  useEffect(() => {
    if (sprayCount > 0) {
      pressAnim.current = 1;
      // Alinha o frasco em ângulo 3/4 elegante por 1.8s para o jato ficar 100% visível
      alignTimer.current = 1.8;
    }
  }, [sprayCount]);

  useFrame((_, rawDelta) => {
    const delta = Math.min(rawDelta, 0.05);

    if (groupRef.current) {
      if (alignTimer.current > 0) {
        alignTimer.current = Math.max(0, alignTimer.current - delta);
        // Alinha em perfil 3/4 (+0.95 rad) para o jato cruzar claramente à direita da tela!
        const targetRot = 0.95;
        const currentY = groupRef.current.rotation.y % (Math.PI * 2);
        groupRef.current.rotation.y = THREE.MathUtils.lerp(currentY, targetRot, delta * 8);
      } else if (autoRotate) {
        // Agora o modelo gerado da foto é 3D sólido completo — gira 360° perfeitamente!
        groupRef.current.rotation.y += delta * 0.34;
      }
    }

    if (capRef.current) {
      const targetY = capOpen ? 2.9 : 1.94;
      const targetX = capOpen ? 0.62 : 0;
      const targetRotZ = capOpen ? -0.38 : 0;
      capRef.current.position.y = THREE.MathUtils.lerp(capRef.current.position.y, targetY, delta * 7);
      capRef.current.position.x = THREE.MathUtils.lerp(capRef.current.position.x, targetX, delta * 7);
      capRef.current.rotation.z = THREE.MathUtils.lerp(capRef.current.rotation.z, targetRotZ, delta * 7);
    }

    if (nozzleRef.current) {
      if (pressAnim.current > 0) {
        pressAnim.current = Math.max(0, pressAnim.current - delta * 4.2);
      }
      const offset = Math.sin(pressAnim.current * Math.PI) * 0.095;
      nozzleRef.current.position.y = 1.62 - offset;
    }
  });

  const orbitNotesList = perfume.notes_pt && perfume.notes_pt.length > 0 ? perfume.notes_pt : perfume.notes;

  return (
    <group>
      <Float speed={1.1} rotationIntensity={0.03} floatIntensity={0.12}>
        <group ref={groupRef} position={[0, -0.38, 0]}>
          {viewMode === 'photo' && perfume.model_url ? (
            <GlbBottleModel
              modelUrl={perfume.model_url}
              capOpen={capOpen}
              sprayCount={sprayCount}
              onTriggerSpray={onTriggerSpray}
            />
          ) : viewMode === 'photo' && perfume.image_url ? (
            <RealBottle3DMesh imageUrl={perfume.image_url} onTriggerSpray={onTriggerSpray} />
          ) : (
            <>
              {/* Corpo fiel ao arquétipo do perfume */}
              <BottleBody
                archetype={archetype}
                glassTint={palette.glassTint}
                liquid={palette.liquid}
                metal={palette.metal}
                labelTexture={labelTexture}
              />

              {/* Canudo interno translúcido */}
              <mesh position={[0, 0.14, 0]}>
                <cylinderGeometry args={[0.028, 0.028, 2.2, 16]} />
                <meshPhysicalMaterial
                  color="#ffffff"
                  transmission={0.78}
                  transparent
                  opacity={0.5}
                  roughness={0.12}
                />
              </mesh>

              {/* Colarinho metálico */}
              <mesh position={[0, 1.44, 0]} castShadow>
                <cylinderGeometry args={[0.31, 0.32, 0.22, 36]} />
                <meshStandardMaterial color={palette.metal} metalness={0.95} roughness={0.15} />
              </mesh>

              {/* Válvula clicável para borrifar */}
              <mesh
                ref={nozzleRef}
                position={[0, 1.62, 0]}
                castShadow
                onClick={(e) => {
                  e.stopPropagation();
                  onTriggerSpray();
                }}
              >
                <cylinderGeometry args={[0.21, 0.21, 0.2, 36]} />
                <meshStandardMaterial color={palette.metal} metalness={0.94} roughness={0.18} />
              </mesh>

              {/* Orifício do bico atomizador */}
              <mesh position={[0, 1.65, 0.212]} rotation={[Math.PI / 2, 0, 0]}>
                <cylinderGeometry args={[0.035, 0.035, 0.02, 16]} />
                <meshStandardMaterial color="#121212" roughness={0.35} />
              </mesh>

              {/* Tampa fiel ao arquétipo (animada) */}
              <group
                ref={capRef}
                position={[0, 1.94, 0]}
                onClick={(e) => {
                  e.stopPropagation();
                  onTriggerSpray();
                }}
              >
                <BottleCap archetype={archetype} metal={palette.metal} capColor={palette.capColor} />
              </group>
            </>
          )}

          {/* Sistema real de borrifada volumétrica (600 micro-gotículas + 65 nuvens de vapor) */}
          <SprayMist sprayCount={sprayCount} color={perfume.visual.accent} />
        </group>
      </Float>

      {showOrbitNotes && <OrbitingNotes notes={orbitNotesList} accent={perfume.visual.accent} />}

      <LuxuryPedestal metal={palette.metal} />
    </group>
  );
}

interface PerfumeBottle3DProps {
  perfume: Perfume;
  autoRotate: boolean;
}

export function PerfumeBottle3D({ perfume, autoRotate }: PerfumeBottle3DProps) {
  const [capOpen, setCapOpen] = useState(false);
  const [sprayCount, setSprayCount] = useState(0);
  const [floatingNotes, setFloatingNotes] = useState<string[]>([]);
  const [mood, setMood] = useState<StudioMood>('studio');
  const [showOrbitNotes, setShowOrbitNotes] = useState(false);
  const [viewMode, setViewMode] = useState<'photo' | 'sculpture'>(
    perfume.image_url ? 'photo' : 'sculpture'
  );

  const archetype = useMemo(() => resolveBottleArchetype(perfume), [perfume]);

  useEffect(() => {
    setCapOpen(false);
    setFloatingNotes([]);
    setViewMode(perfume.image_url ? 'photo' : 'sculpture');
  }, [perfume.id, perfume.image_url]);

  const handleSpray = () => {
    setCapOpen(true);
    setSprayCount((c) => c + 1);
    playSpraySound();
    const sourceNotes =
      (perfume.top_notes_pt && perfume.top_notes_pt.length > 0
        ? perfume.top_notes_pt
        : perfume.notes_pt ?? perfume.notes) || [];
    setFloatingNotes(sourceNotes.slice(0, 4));
  };

  useEffect(() => {
    if (floatingNotes.length === 0) return;
    const t = setTimeout(() => setFloatingNotes([]), 2800);
    return () => clearTimeout(t);
  }, [floatingNotes, sprayCount]);

  return (
    <div className="relative h-[510px] w-full overflow-hidden rounded-3xl border border-white/10 bg-[#0b0a09]">
      {/* Aura luminosa de fundo */}
      <div
        className="pointer-events-none absolute inset-0 opacity-30 blur-3xl transition-colors duration-700"
        style={{
          background:
            mood === 'golden'
              ? `radial-gradient(circle at 50% 45%, #d98c3f, transparent 62%)`
              : mood === 'night'
                ? `radial-gradient(circle at 50% 45%, ${perfume.visual.accent}, #150e24 58%, transparent 78%)`
                : `radial-gradient(circle at 50% 48%, ${perfume.visual.liquid}, transparent 62%)`,
        }}
      />

      {/* Marca d'água editorial da casa */}
      <div className="pointer-events-none absolute inset-x-0 top-12 select-none text-center opacity-[0.045]">
        <p className="font-serif text-7xl font-light uppercase tracking-[0.2em] text-white">
          {perfume.house}
        </p>
      </div>

      {/* Controles superiores: Modelo 3D Real (.glb) / Foto Real vs Escultura 3D */}
      <div className="absolute inset-x-4 top-3.5 z-10 flex flex-wrap items-center justify-between gap-2">
        {perfume.model_url || perfume.image_url ? (
          <div className="flex items-center gap-1 rounded-full border border-white/10 bg-black/65 p-0.5 backdrop-blur-md">
            <button
              onClick={() => setViewMode('photo')}
              className={`rounded-full px-2.5 py-1 text-[10px] font-medium uppercase tracking-wider transition ${
                viewMode === 'photo'
                  ? 'bg-[#c8a97e] text-black'
                  : 'text-stone-400 hover:text-stone-200'
              }`}
            >
              {perfume.model_url
                ? perfume.model_style && MODEL_STYLE_LABEL[perfume.model_style]
                  ? `✦ 3D Blender • ${MODEL_STYLE_LABEL[perfume.model_style]}`
                  : perfume.model_fidelity
                    ? `✦ 3D Blender • ${Math.round(perfume.model_fidelity)}% fiel`
                    : '✦ Modelo 3D Real'
                : '3D da Foto Real'}
            </button>
            <button
              onClick={() => setViewMode('sculpture')}
              className={`rounded-full px-2.5 py-1 text-[10px] font-medium uppercase tracking-wider transition ${
                viewMode === 'sculpture'
                  ? 'bg-[#c8a97e] text-black'
                  : 'text-stone-400 hover:text-stone-200'
              }`}
            >
              Escultura 3D
            </button>
          </div>
        ) : (
          <span className="rounded-full border border-white/10 bg-black/60 px-3 py-1 text-[10px] uppercase tracking-[0.18em] text-[#c8a97e] backdrop-blur-md">
            {ARCHETYPE_LABEL[archetype]}
          </span>
        )}

        <div className="flex items-center gap-1 rounded-full border border-white/10 bg-black/65 p-0.5 backdrop-blur-md">
          {(
            [
              { id: 'studio', label: 'Estúdio' },
              { id: 'golden', label: 'Dourado' },
              { id: 'night', label: 'Noturno' },
            ] as const
          ).map((item) => (
            <button
              key={item.id}
              onClick={() => setMood(item.id)}
              className={`rounded-full px-2.5 py-1 text-[10px] font-medium uppercase tracking-wider transition ${
                mood === item.id ? 'bg-[#c8a97e] text-black' : 'text-stone-400 hover:text-stone-200'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      <Canvas
        shadows
        camera={{ position: [0.3, 0.55, 5.5], fov: 35 }}
        dpr={[1, 2]}
        gl={{
          antialias: true,
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.18,
        }}
      >
        <ambientLight intensity={mood === 'night' ? 0.25 : 0.42} />
        <spotLight
          position={[4.5, 7, 5]}
          angle={0.35}
          penumbra={0.85}
          intensity={mood === 'golden' ? 2.1 : 1.7}
          castShadow
          color={mood === 'golden' ? '#ffd399' : '#fff8ee'}
        />
        <pointLight
          position={[-4, 2.2, -3]}
          intensity={mood === 'night' ? 1.6 : 1.15}
          color={mood === 'night' ? '#8b7dff' : perfume.visual.accent}
        />
        {/* Rim light traseiro que acende o líquido colorido dentro do vidro */}
        <pointLight position={[0, 0.4, -3.2]} intensity={2.2} distance={8} color={perfume.visual.accent} />
        <pointLight position={[3, -1.5, 3]} intensity={0.65} color="#ffffff" />

        <Suspense fallback={null}>
          {/* Softboxes verticais reais de fotografia de produto para reflexos nítidos no vidro */}
          <Environment resolution={256}>
            <group rotation={[-Math.PI / 3, 0, 1]}>
              <Lightformer
                form="rect"
                intensity={mood === 'golden' ? 3.5 : 2.8}
                color={mood === 'golden' ? '#ffe0b5' : '#ffffff'}
                position={[-5, 2, 3]}
                scale={[1.8, 9, 1]}
                target={[0, 0, 0]}
              />
              <Lightformer
                form="rect"
                intensity={2.4}
                color={mood === 'night' ? '#9bb5ff' : '#ffffff'}
                position={[5, 2, 2]}
                scale={[1.4, 8, 1]}
                target={[0, 0, 0]}
              />
              <Lightformer
                form="ring"
                intensity={1.6}
                color="#fff6e6"
                position={[0, 6, 0]}
                scale={6}
                target={[0, 0, 0]}
              />
            </group>
          </Environment>

          <BottleStage
            perfume={perfume}
            autoRotate={autoRotate}
            capOpen={capOpen}
            sprayCount={sprayCount}
            showOrbitNotes={showOrbitNotes}
            viewMode={viewMode}
            onTriggerSpray={handleSpray}
          />

          <ContactShadows
            position={[0, -1.64, 0]}
            opacity={0.68}
            scale={6.5}
            blur={2.1}
            far={3.5}
          />
        </Suspense>

        <OrbitControls
          enablePan={false}
          minDistance={3.4}
          maxDistance={7.8}
          minPolarAngle={Math.PI / 5}
          maxPolarAngle={Math.PI / 1.92}
          enableDamping
          dampingFactor={0.07}
        />
      </Canvas>

      {/* Banner das notas liberadas na 1ª borrifada */}
      {floatingNotes.length > 0 && (
        <div className="pointer-events-none absolute inset-x-0 top-14 z-10 flex justify-center px-4">
          <span className="rounded-full border border-[#c8a97e]/45 bg-black/80 px-4 py-1.5 text-[11px] uppercase tracking-[0.16em] text-[#f5dfb8] shadow-xl backdrop-blur-md">
            ✦ Névoa liberada: {floatingNotes.join(' • ')}
          </span>
        </div>
      )}

      {/* Barra inferior de interações 3D */}
      <div className="absolute inset-x-4 bottom-4 z-10 flex flex-wrap items-center justify-between gap-2">
        <button
          onClick={() => setShowOrbitNotes((v) => !v)}
          className={`rounded-full border px-3.5 py-1.5 text-xs font-medium backdrop-blur-md transition ${
            showOrbitNotes
              ? 'border-[#c8a97e] bg-[#c8a97e]/20 text-[#f5dfb8]'
              : 'border-white/15 bg-black/70 text-stone-300 hover:border-white/35'
          }`}
        >
          {showOrbitNotes ? 'Ocultar Notas 3D' : 'Notas em Órbita 3D'}
        </button>

        <div className="flex items-center gap-2">
          {(viewMode === 'sculpture' || Boolean(perfume.model_url)) && (
            <button
              onClick={() => setCapOpen((v) => !v)}
              className="rounded-full border border-white/15 bg-black/70 px-3.5 py-1.5 text-xs font-medium text-stone-200 backdrop-blur-md transition hover:border-white/35 hover:text-white"
            >
              {capOpen ? 'Fechar tampa' : 'Abrir tampa'}
            </button>
          )}
          <button
            onClick={handleSpray}
            className="rounded-full px-4 py-1.5 text-xs font-semibold tracking-wide text-black shadow-lg transition hover:brightness-110 active:scale-95"
            style={{ backgroundColor: perfume.visual.accent }}
          >
            ✦ Borrifar
          </button>
        </div>
      </div>
    </div>
  );
}
