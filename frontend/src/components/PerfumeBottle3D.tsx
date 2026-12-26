import { Suspense, useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { ContactShadows, Environment, Float, OrbitControls, RoundedBox } from '@react-three/drei';
import * as THREE from 'three';
import type { Perfume } from '../types';

function createLabelTexture(perfume: Perfume): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 640;
  const ctx = canvas.getContext('2d')!;

  // Fundo estilo papel algodão / luxo off-white
  ctx.fillStyle = '#f8f4ec';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Moldura dupla fina
  ctx.strokeStyle = '#27231f';
  ctx.lineWidth = 4;
  ctx.strokeRect(24, 24, canvas.width - 48, canvas.height - 48);
  ctx.lineWidth = 1.5;
  ctx.strokeRect(36, 36, canvas.width - 72, canvas.height - 72);

  // Marca no topo
  ctx.fillStyle = '#5c5346';
  ctx.font = '600 22px Georgia, serif';
  ctx.textAlign = 'center';
  const houseText = perfume.house.toUpperCase().slice(0, 26);
  ctx.fillText(houseText, canvas.width / 2, 130);

  // Linha decorativa
  ctx.fillStyle = perfume.visual.accent;
  ctx.fillRect(canvas.width / 2 - 48, 158, 96, 3);

  // Nome do perfume com quebra de linha automática
  ctx.fillStyle = '#181512';
  ctx.font = '700 44px Georgia, serif';
  const words = perfume.name.split(' ');
  const lines: string[] = [];
  let current = '';
  for (const w of words) {
    const test = current ? `${current} ${w}` : w;
    if (ctx.measureText(test).width > 390 && current) {
      lines.push(current);
      current = w;
    } else {
      current = test;
    }
  }
  if (current) lines.push(current);

  const visibleLines = lines.slice(0, 3);
  const startY = 300 - ((visibleLines.length - 1) * 52) / 2;
  visibleLines.forEach((line, i) => {
    ctx.fillText(line, canvas.width / 2, startY + i * 54);
  });

  // Família olfativa
  ctx.fillStyle = '#6b6054';
  ctx.font = 'italic 22px Georgia, serif';
  ctx.fillText(perfume.family_pt, canvas.width / 2, 465);

  // Concentração no rodapé
  ctx.fillStyle = '#27231f';
  ctx.font = '600 20px system-ui, sans-serif';
  ctx.fillText(perfume.concentration_label.toUpperCase(), canvas.width / 2, 535);

  ctx.fillStyle = '#8b8072';
  ctx.font = '500 17px system-ui, sans-serif';
  ctx.fillText('100 ML  •  3.4 FL.OZ', canvas.width / 2, 575);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

interface BottleMeshProps {
  perfume: Perfume;
  autoRotate: boolean;
}

function BottleMesh({ perfume, autoRotate }: BottleMeshProps) {
  const groupRef = useRef<THREE.Group>(null);
  const labelTexture = useMemo(() => createLabelTexture(perfume), [perfume]);

  useEffect(() => {
    return () => {
      labelTexture.dispose();
    };
  }, [labelTexture]);

  useFrame((_, delta) => {
    if (autoRotate && groupRef.current) {
      groupRef.current.rotation.y += delta * 0.45;
    }
  });

  const { shape, liquid, metal } = perfume.visual;
  const isCyl = shape === 'cylindrical';
  const isRounded = shape === 'rounded';

  const glassProps = {
    color: '#ffffff',
    transmission: 0.94,
    opacity: 1,
    transparent: true,
    roughness: 0.05,
    ior: 1.52,
    thickness: 0.9,
    clearcoat: 1,
    clearcoatRoughness: 0.04,
    reflectivity: 0.9,
  };

  return (
    <Float speed={1.4} rotationIntensity={0.08} floatIntensity={0.22}>
      <group ref={groupRef} position={[0, -0.35, 0]}>
        {/* Corpo de vidro + Líquido interno */}
        {isCyl ? (
          <>
            <mesh castShadow receiveShadow position={[0, 0, 0]}>
              <cylinderGeometry args={[0.92, 0.92, 2.35, 64]} />
              <meshPhysicalMaterial {...glassProps} />
            </mesh>
            <mesh position={[0, -0.14, 0]}>
              <cylinderGeometry args={[0.8, 0.8, 1.82, 48]} />
              <meshPhysicalMaterial
                color={liquid}
                transmission={0.55}
                transparent
                opacity={0.92}
                roughness={0.08}
                ior={1.36}
                thickness={1.2}
              />
            </mesh>
            {/* Rótulo curvo no cilindro */}
            <mesh position={[0, 0.02, 0]}>
              <cylinderGeometry args={[0.928, 0.928, 1.35, 48, 1, true, -0.58, 1.16]} />
              <meshStandardMaterial map={labelTexture} roughness={0.65} metalness={0.02} />
            </mesh>
          </>
        ) : (
          <>
            <RoundedBox
              args={isRounded ? [1.85, 2.25, 1.05] : [1.75, 2.35, 0.98]}
              radius={isRounded ? 0.34 : 0.14}
              smoothness={8}
              castShadow
              receiveShadow
            >
              <meshPhysicalMaterial {...glassProps} />
            </RoundedBox>
            <RoundedBox
              args={isRounded ? [1.58, 1.72, 0.8] : [1.5, 1.82, 0.74]}
              radius={isRounded ? 0.24 : 0.08}
              smoothness={6}
              position={[0, -0.15, 0]}
            >
              <meshPhysicalMaterial
                color={liquid}
                transmission={0.52}
                transparent
                opacity={0.92}
                roughness={0.08}
                ior={1.36}
                thickness={1.1}
              />
            </RoundedBox>
            {/* Rótulo frontal plano */}
            <mesh position={[0, 0.02, isRounded ? 0.532 : 0.498]}>
              <planeGeometry args={[1.18, 1.46]} />
              <meshStandardMaterial map={labelTexture} roughness={0.65} metalness={0.02} />
            </mesh>
          </>
        )}

        {/* Base espessa de cristal (dá peso realista ao vidro) */}
        <mesh position={[0, -1.04, 0]}>
          {isCyl ? (
            <cylinderGeometry args={[0.88, 0.88, 0.24, 48]} />
          ) : (
            <boxGeometry args={[1.64, 0.24, 0.88]} />
          )}
          <meshPhysicalMaterial
            color="#f5f5f5"
            transmission={0.85}
            transparent
            roughness={0.08}
            ior={1.54}
            thickness={1.4}
          />
        </mesh>

        {/* Canudo interno do borrifador */}
        <mesh position={[0, 0.12, 0]}>
          <cylinderGeometry args={[0.032, 0.032, 2.25, 16]} />
          <meshPhysicalMaterial
            color="#ffffff"
            transmission={0.75}
            transparent
            opacity={0.55}
            roughness={0.15}
          />
        </mesh>

        {/* Pescoço de vidro */}
        <mesh position={[0, 1.28, 0]}>
          <cylinderGeometry args={[0.29, 0.34, 0.26, 32]} />
          <meshPhysicalMaterial {...glassProps} />
        </mesh>

        {/* Colarinho metálico */}
        <mesh position={[0, 1.44, 0]} castShadow>
          <cylinderGeometry args={[0.31, 0.32, 0.22, 32]} />
          <meshStandardMaterial color={metal} metalness={0.95} roughness={0.18} />
        </mesh>

        {/* Válvula do borrifador */}
        <mesh position={[0, 1.62, 0]} castShadow>
          <cylinderGeometry args={[0.21, 0.21, 0.18, 32]} />
          <meshStandardMaterial color={metal} metalness={0.92} roughness={0.22} />
        </mesh>

        {/* Tampa superior */}
        {isCyl ? (
          <mesh position={[0, 1.92, 0]} castShadow>
            <cylinderGeometry args={[0.42, 0.42, 0.62, 40]} />
            <meshStandardMaterial color={metal} metalness={0.88} roughness={0.2} />
          </mesh>
        ) : (
          <RoundedBox args={[0.78, 0.62, 0.72]} radius={0.08} smoothness={4} position={[0, 1.92, 0]} castShadow>
            <meshStandardMaterial color="#1b1918" metalness={0.55} roughness={0.25} />
          </RoundedBox>
        )}
      </group>
    </Float>
  );
}

interface PerfumeBottle3DProps {
  perfume: Perfume;
  autoRotate: boolean;
}

export function PerfumeBottle3D({ perfume, autoRotate }: PerfumeBottle3DProps) {
  return (
    <div className="relative h-[420px] w-full overflow-hidden rounded-2xl border border-zinc-800 bg-gradient-to-b from-zinc-900 via-zinc-950 to-black">
      {/* Glow ambiental sutil na cor do perfume */}
      <div
        className="pointer-events-none absolute inset-0 opacity-25 blur-3xl transition-colors duration-700"
        style={{
          background: `radial-gradient(circle at 50% 45%, ${perfume.visual.liquid}, transparent 65%)`,
        }}
      />

      <Canvas shadows camera={{ position: [0, 0.45, 5.2], fov: 36 }} dpr={[1, 2]}>
        <ambientLight intensity={0.45} />
        <spotLight
          position={[5, 7, 5]}
          angle={0.35}
          penumbra={0.8}
          intensity={1.6}
          castShadow
          color="#fff7ea"
        />
        <pointLight position={[-4, 2, -3]} intensity={0.8} color={perfume.visual.accent} />
        <pointLight position={[3, -2, 3]} intensity={0.5} color="#ffffff" />

        <Suspense fallback={null}>
          <Environment preset="studio" />
          <BottleMesh perfume={perfume} autoRotate={autoRotate} />
          <ContactShadows
            position={[0, -1.65, 0]}
            opacity={0.55}
            scale={7}
            blur={2.4}
            far={4}
          />
        </Suspense>

        <OrbitControls
          enablePan={false}
          minDistance={3.4}
          maxDistance={7.5}
          minPolarAngle={Math.PI / 5}
          maxPolarAngle={Math.PI / 1.85}
          enableDamping
          dampingFactor={0.07}
        />
      </Canvas>

      <div className="pointer-events-none absolute bottom-3 left-3 rounded-full border border-zinc-800/80 bg-zinc-950/75 px-3 py-1 text-xs text-zinc-400 backdrop-blur">
        Arraste para girar 360° • Scroll para zoom
      </div>
    </div>
  );
}
