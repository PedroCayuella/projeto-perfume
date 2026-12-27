import { Suspense, useEffect, useMemo, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import { ContactShadows, Environment, Html, OrbitControls, RoundedBox } from '@react-three/drei';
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

interface ShelfBottleProps {
  perfume: Perfume;
  position: [number, number, number];
  onSelect: (perfume: Perfume) => void;
}

function ShelfBottle({ perfume, position, onSelect }: ShelfBottleProps) {
  const [hovered, setHovered] = useState(false);
  const archetype = useMemo(() => resolveBottleArchetype(perfume), [perfume]);
  const palette = useMemo(() => resolveBottlePalette(perfume, archetype), [perfume, archetype]);
  const labelTex = useMemo(
    () =>
      createBottleLabelTexture(
        perfume,
        palette.labelBg,
        palette.labelText,
        perfume.visual.accent
      ),
    [perfume, palette.labelBg, palette.labelText]
  );

  useEffect(() => {
    document.body.style.cursor = hovered ? 'pointer' : 'auto';
    return () => {
      document.body.style.cursor = 'auto';
    };
  }, [hovered]);

  useEffect(() => {
    return () => labelTex.dispose();
  }, [labelTex]);

  return (
    <group
      position={[position[0], position[1] + (hovered ? 0.08 : 0), position[2]]}
      scale={0.44}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(perfume);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHovered(true);
      }}
      onPointerOut={() => setHovered(false)}
    >
      {perfume.model_url ? (
        <GlbBottleModel modelUrl={perfume.model_url} onTriggerSpray={() => onSelect(perfume)} />
      ) : perfume.image_url ? (
        <RealBottle3DMesh imageUrl={perfume.image_url} onTriggerSpray={() => onSelect(perfume)} />
      ) : (
        <>
          <BottleBody
            archetype={archetype}
            glassTint={palette.glassTint}
            liquid={palette.liquid}
            metal={palette.metal}
            labelTexture={labelTex}
          />

          {/* Colarinho + Tampa fiel */}
          <mesh position={[0, 1.42, 0]} castShadow>
            <cylinderGeometry args={[0.3, 0.31, 0.24, 24]} />
            <meshStandardMaterial color={palette.metal} metalness={0.92} roughness={0.2} />
          </mesh>
          <group position={[0, 1.88, 0]}>
            <BottleCap archetype={archetype} metal={palette.metal} capColor={palette.capColor} />
          </group>
        </>
      )}

      {hovered && (
        <Html position={[0, 2.7, 0]} center distanceFactor={8}>
          <div className="pointer-events-none whitespace-nowrap rounded-lg border border-amber-500/40 bg-zinc-950/95 px-3 py-1.5 text-center shadow-xl backdrop-blur">
            <p className="text-xs font-semibold text-white">{perfume.name}</p>
            <p className="text-[10px] text-amber-300">{perfume.house} • Clique para abrir</p>
          </div>
        </Html>
      )}
    </group>
  );
}

/** Parede ripada moderna de quarto/closet + prateleiras de madeira nogueira com LED quente */
function BedroomShelfEnvironment({ tierCount }: { tierCount: number }) {
  const slats = useMemo(() => {
    const arr: number[] = [];
    for (let x = -5.6; x <= 5.6; x += 0.38) {
      arr.push(x);
    }
    return arr;
  }, []);

  const shelfYPositions = tierCount === 1 ? [-0.55] : [-1.15, 0.85];

  return (
    <group>
      {/* Parede de fundo escura */}
      <mesh position={[0, 0.2, -1.35]} receiveShadow>
        <boxGeometry args={[14, 7.5, 0.2]} />
        <meshStandardMaterial color="#191614" roughness={0.9} />
      </mesh>

      {/* Painel ripado de madeira (estilo quarto/closet planejado) */}
      {slats.map((x, idx) => (
        <mesh key={idx} position={[x, 0.2, -1.2]} receiveShadow>
          <boxGeometry args={[0.2, 7.2, 0.12]} />
          <meshStandardMaterial color="#2a211b" roughness={0.78} metalness={0.05} />
        </mesh>
      ))}

      {/* Prateleiras flutuantes de madeira nogueira + fita de LED quente */}
      {shelfYPositions.map((y, idx) => (
        <group key={idx} position={[0, y, -0.35]}>
          <RoundedBox args={[7.8, 0.22, 1.75]} radius={0.03} smoothness={4} receiveShadow castShadow>
            <meshStandardMaterial color="#4a3324" roughness={0.55} metalness={0.08} />
          </RoundedBox>
          {/* Fita de LED quente embutida na parte traseira superior da prateleira */}
          <mesh position={[0, 0.12, -0.76]}>
            <boxGeometry args={[7.4, 0.03, 0.05]} />
            <meshStandardMaterial color="#ffdfa8" emissive="#ffb85c" emissiveIntensity={2.2} />
          </mesh>
          <pointLight position={[0, 0.75, -0.3]} intensity={1.1} distance={5} color="#ffd599" />
        </group>
      ))}

      {/* Aparador/base inferior do ambiente */}
      <mesh position={[0, -2.8, 0.2]} receiveShadow>
        <boxGeometry args={[14, 0.3, 5]} />
        <meshStandardMaterial color="#141210" roughness={0.85} />
      </mesh>
    </group>
  );
}

interface Shelf3DProps {
  perfumes: Perfume[];
  onSelectPerfume: (perfume: Perfume) => void;
}

export function Shelf3D({ perfumes, onSelectPerfume }: Shelf3DProps) {
  const maxPerShelf = 5;
  const visiblePerfumes = perfumes.slice(0, 10);
  const tierCount = visiblePerfumes.length > maxPerShelf ? 2 : 1;

  const positioned = useMemo(() => {
    const shelfY = tierCount === 1 ? [-0.55] : [-1.15, 0.85];
    return visiblePerfumes.map((p, idx) => {
      const tier = Math.floor(idx / maxPerShelf);
      const inTierIdx = idx % maxPerShelf;
      const countInThisTier =
        tier === 0
          ? Math.min(visiblePerfumes.length, maxPerShelf)
          : visiblePerfumes.length - maxPerShelf;
      const spacing = 1.38;
      const startX = -((countInThisTier - 1) * spacing) / 2;
      const x = startX + inTierIdx * spacing;
      // Superfície superior da prateleira (y + 0.11) + metade da altura do frasco escalado (~0.52)
      const y = shelfY[tier] + 0.63;
      const z = -0.25;
      return { perfume: p, position: [x, y, z] as [number, number, number] };
    });
  }, [visiblePerfumes, tierCount]);

  return (
    <div className="relative h-[460px] w-full overflow-hidden rounded-2xl border border-zinc-800 bg-zinc-950 shadow-2xl">
      <Canvas
        shadows
        camera={{ position: [0, tierCount === 2 ? 0.3 : 0.1, tierCount === 2 ? 6.9 : 5.8], fov: 38 }}
        dpr={[1, 2]}
      >
        <color attach="background" args={['#12100e']} />
        <fog attach="fog" args={['#12100e', 10, 22]} />

        <ambientLight intensity={0.4} color="#fff1dc" />
        <spotLight
          position={[0, 5.5, 5.5]}
          angle={0.55}
          penumbra={0.85}
          intensity={1.5}
          castShadow
          color="#fff4e0"
        />
        <pointLight position={[-4.5, 2, 3]} intensity={0.65} color="#ffd9a0" />
        <pointLight position={[4.5, 2, 3]} intensity={0.65} color="#e6ecff" />

        <Suspense fallback={null}>
          <Environment preset="apartment" />
          <BedroomShelfEnvironment tierCount={tierCount} />

          {positioned.map(({ perfume, position }) => (
            <ShelfBottle
              key={perfume.id}
              perfume={perfume}
              position={position}
              onSelect={onSelectPerfume}
            />
          ))}

          <ContactShadows
            position={[0, tierCount === 1 ? -0.43 : -1.03, -0.25]}
            opacity={0.55}
            scale={8}
            blur={2}
            far={2}
          />
        </Suspense>

        <OrbitControls
          enablePan={false}
          minDistance={3.8}
          maxDistance={9}
          minAzimuthAngle={-Math.PI / 3.2}
          maxAzimuthAngle={Math.PI / 3.2}
          minPolarAngle={Math.PI / 3.2}
          maxPolarAngle={Math.PI / 1.85}
          enableDamping
          dampingFactor={0.08}
        />
      </Canvas>

      <div className="pointer-events-none absolute left-4 top-4 rounded-full border border-amber-500/30 bg-zinc-950/80 px-3.5 py-1 text-xs font-medium text-amber-200 backdrop-blur">
        Minha Prateleira 3D • {perfumes.length} {perfumes.length === 1 ? 'frasco' : 'frascos'}
      </div>

      <div className="pointer-events-none absolute bottom-3 left-4 rounded-full border border-zinc-800/80 bg-zinc-950/80 px-3 py-1 text-xs text-zinc-400 backdrop-blur">
        Arraste para olhar o ambiente • Clique em um frasco para inspecionar
      </div>
    </div>
  );
}
