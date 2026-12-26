import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { ContactShadows, Environment, Float, OrbitControls, RoundedBox } from '@react-three/drei';
import * as THREE from 'three';
import type { Perfume } from '../types';

/** Sintetiza um som suave e realista de borrifada usando Web Audio API */
function playSpraySound() {
  try {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const duration = 0.28;
    const bufferSize = Math.floor(ctx.sampleRate * duration);
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      const env = Math.pow(1 - i / bufferSize, 1.8) * Math.min(1, i / (ctx.sampleRate * 0.015));
      data[i] = (Math.random() * 2 - 1) * env * 0.28;
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buffer;

    const filter = ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(4200, ctx.currentTime);
    filter.Q.setValueAtTime(0.8, ctx.currentTime);

    noise.connect(filter);
    filter.connect(ctx.destination);
    noise.start();
    noise.onended = () => ctx.close();
  } catch {
    // Silencioso se o navegador bloquear áudio
  }
}

function createLabelTexture(perfume: Perfume): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 640;
  const ctx = canvas.getContext('2d')!;

  ctx.fillStyle = '#f6f1e7';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.strokeStyle = '#221e1a';
  ctx.lineWidth = 3;
  ctx.strokeRect(24, 24, canvas.width - 48, canvas.height - 48);
  ctx.lineWidth = 1;
  ctx.strokeRect(36, 36, canvas.width - 72, canvas.height - 72);

  ctx.fillStyle = '#62584c';
  ctx.font = '600 21px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.fillText(perfume.house.toUpperCase().slice(0, 26), canvas.width / 2, 128);

  ctx.fillStyle = perfume.visual.accent;
  ctx.fillRect(canvas.width / 2 - 44, 154, 88, 2.5);

  ctx.fillStyle = '#161310';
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
  const startY = 298 - ((visibleLines.length - 1) * 52) / 2;
  visibleLines.forEach((line, i) => {
    ctx.fillText(line, canvas.width / 2, startY + i * 54);
  });

  ctx.fillStyle = '#6b6054';
  ctx.font = 'italic 22px Georgia, serif';
  ctx.fillText(perfume.family_pt, canvas.width / 2, 466);

  ctx.fillStyle = '#221e1a';
  ctx.font = '600 19px system-ui, sans-serif';
  ctx.fillText(perfume.concentration_label.toUpperCase(), canvas.width / 2, 535);

  ctx.fillStyle = '#8b8072';
  ctx.font = '500 16px system-ui, sans-serif';
  ctx.fillText('100 ML  •  3.4 FL.OZ', canvas.width / 2, 574);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

/** Sistema de partículas 3D que simula a névoa fina do perfume sendo borrifado */
function SprayMistParticles({ sprayCount, color }: { sprayCount: number; color: string }) {
  const count = 110;
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  const particles = useRef(
    Array.from({ length: count }, () => ({
      pos: new THREE.Vector3(0, 1.65, 0.22),
      vel: new THREE.Vector3(0, 0, 0),
      life: 0,
      maxLife: 1,
      size: 0.03,
    }))
  );

  useEffect(() => {
    if (sprayCount === 0) return;
    particles.current.forEach((p) => {
      const spreadX = (Math.random() - 0.5) * 0.95;
      const spreadY = (Math.random() - 0.3) * 0.85;
      const forwardZ = 1.6 + Math.random() * 1.9;
      p.pos.set(0, 1.64, 0.22);
      p.vel.set(spreadX, spreadY + 0.35, forwardZ);
      p.life = 0.001;
      p.maxLife = 0.65 + Math.random() * 0.65;
      p.size = 0.018 + Math.random() * 0.04;
    });
  }, [sprayCount]);

  useFrame((_, delta) => {
    const mesh = meshRef.current;
    if (!mesh) return;

    for (let i = 0; i < count; i++) {
      const p = particles.current[i];
      if (p.life > 0 && p.life < p.maxLife) {
        p.life += delta;
        p.vel.multiplyScalar(1 - delta * 2.1);
        p.pos.addScaledVector(p.vel, delta);
        const progress = p.life / p.maxLife;
        const scale = p.size * (0.6 + progress * 2.2) * Math.sin(Math.min(1, progress) * Math.PI);
        dummy.position.copy(p.pos);
        dummy.scale.setScalar(Math.max(0.0001, scale));
      } else {
        dummy.position.set(0, -20, 0);
        dummy.scale.setScalar(0.0001);
      }
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  });

  return (
    <instancedMesh ref={meshRef} args={[undefined, undefined, count]}>
      <sphereGeometry args={[1, 8, 8]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={0.7}
        transparent
        opacity={0.42}
        roughness={0.2}
        depthWrite={false}
      />
    </instancedMesh>
  );
}

interface BottleMeshProps {
  perfume: Perfume;
  autoRotate: boolean;
  capOpen: boolean;
  sprayCount: number;
  onTriggerSpray: () => void;
}

function BottleMesh({ perfume, autoRotate, capOpen, sprayCount, onTriggerSpray }: BottleMeshProps) {
  const groupRef = useRef<THREE.Group>(null);
  const capRef = useRef<THREE.Group>(null);
  const nozzleRef = useRef<THREE.Mesh>(null);
  const pressAnim = useRef(0);

  const labelTexture = useMemo(() => createLabelTexture(perfume), [perfume]);

  useEffect(() => {
    return () => {
      labelTexture.dispose();
    };
  }, [labelTexture]);

  useEffect(() => {
    if (sprayCount > 0) {
      pressAnim.current = 1;
    }
  }, [sprayCount]);

  useFrame((_, delta) => {
    if (autoRotate && groupRef.current) {
      groupRef.current.rotation.y += delta * 0.38;
    }
    if (capRef.current) {
      const targetY = capOpen ? 2.85 : 1.92;
      const targetX = capOpen ? 0.55 : 0;
      const targetRotZ = capOpen ? -0.35 : 0;
      capRef.current.position.y = THREE.MathUtils.lerp(capRef.current.position.y, targetY, delta * 6.5);
      capRef.current.position.x = THREE.MathUtils.lerp(capRef.current.position.x, targetX, delta * 6.5);
      capRef.current.rotation.z = THREE.MathUtils.lerp(capRef.current.rotation.z, targetRotZ, delta * 6.5);
    }
    if (nozzleRef.current) {
      if (pressAnim.current > 0) {
        pressAnim.current = Math.max(0, pressAnim.current - delta * 4.5);
      }
      const offset = Math.sin(pressAnim.current * Math.PI) * 0.085;
      nozzleRef.current.position.y = 1.62 - offset;
    }
  });

  const { shape, liquid, metal, accent } = perfume.visual;
  const isCyl = shape === 'cylindrical';
  const isRounded = shape === 'rounded';

  const glassProps = {
    color: '#ffffff',
    transmission: 0.94,
    opacity: 1,
    transparent: true,
    roughness: 0.04,
    ior: 1.52,
    thickness: 0.9,
    clearcoat: 1,
    clearcoatRoughness: 0.03,
    reflectivity: 0.95,
  };

  return (
    <Float speed={1.2} rotationIntensity={0.05} floatIntensity={0.18}>
      <group ref={groupRef} position={[0, -0.38, 0]}>
        {isCyl ? (
          <>
            <mesh castShadow receiveShadow>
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
            <mesh position={[0, 0.02, 0]}>
              <cylinderGeometry args={[0.928, 0.928, 1.35, 48, 1, true, -0.58, 1.16]} />
              <meshStandardMaterial map={labelTexture} roughness={0.62} metalness={0.02} />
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
            <mesh position={[0, 0.02, isRounded ? 0.532 : 0.498]}>
              <planeGeometry args={[1.18, 1.46]} />
              <meshStandardMaterial map={labelTexture} roughness={0.62} metalness={0.02} />
            </mesh>
          </>
        )}

        {/* Base espessa de cristal */}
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

        {/* Canudo interno */}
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

        {/* Pescoço + Colarinho metálico */}
        <mesh position={[0, 1.28, 0]}>
          <cylinderGeometry args={[0.29, 0.34, 0.26, 32]} />
          <meshPhysicalMaterial {...glassProps} />
        </mesh>
        <mesh position={[0, 1.44, 0]} castShadow>
          <cylinderGeometry args={[0.31, 0.32, 0.22, 32]} />
          <meshStandardMaterial color={metal} metalness={0.95} roughness={0.16} />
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
          <cylinderGeometry args={[0.21, 0.21, 0.19, 32]} />
          <meshStandardMaterial color={metal} metalness={0.94} roughness={0.2} />
        </mesh>

        {/* Pontinho preto do bico do spray */}
        <mesh position={[0, 1.64, 0.21]}>
          <cylinderGeometry args={[0.032, 0.032, 0.02, 16]} />
          <meshStandardMaterial color="#111111" roughness={0.4} />
        </mesh>

        {/* Tampa animada */}
        <group
          ref={capRef}
          position={[0, 1.92, 0]}
          onClick={(e) => {
            e.stopPropagation();
            onTriggerSpray();
          }}
        >
          {isCyl ? (
            <mesh castShadow>
              <cylinderGeometry args={[0.42, 0.42, 0.62, 40]} />
              <meshStandardMaterial color={metal} metalness={0.88} roughness={0.2} />
            </mesh>
          ) : (
            <RoundedBox args={[0.78, 0.62, 0.72]} radius={0.08} smoothness={4} castShadow>
              <meshStandardMaterial color="#181615" metalness={0.6} roughness={0.22} />
            </RoundedBox>
          )}
        </group>

        {/* Partículas 3D da borrifada */}
        <SprayMistParticles sprayCount={sprayCount} color={accent} />
      </group>
    </Float>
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

  useEffect(() => {
    setCapOpen(false);
    setFloatingNotes([]);
  }, [perfume.id]);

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
    const t = setTimeout(() => setFloatingNotes([]), 2600);
    return () => clearTimeout(t);
  }, [floatingNotes, sprayCount]);

  return (
    <div className="relative h-[470px] w-full overflow-hidden rounded-3xl border border-white/10 bg-[#0d0c0b]">
      {/* Aura luminosa que respira com a cor do perfume */}
      <div
        className="pointer-events-none absolute inset-0 opacity-30 blur-3xl transition-colors duration-700"
        style={{
          background: `radial-gradient(circle at 50% 48%, ${perfume.visual.liquid}, transparent 62%)`,
        }}
      />

      {/* Tipografia editorial gigante de marca d'água no fundo */}
      <div className="pointer-events-none absolute inset-x-0 top-10 select-none text-center opacity-[0.04]">
        <p className="font-serif text-7xl font-light uppercase tracking-[0.2em] text-white">
          {perfume.house}
        </p>
      </div>

      <Canvas shadows camera={{ position: [0, 0.5, 5.4], fov: 35 }} dpr={[1, 2]}>
        <ambientLight intensity={0.42} />
        <spotLight
          position={[5, 7, 5]}
          angle={0.35}
          penumbra={0.85}
          intensity={1.7}
          castShadow
          color="#fff6e8"
        />
        <pointLight position={[-4, 2, -3]} intensity={0.85} color={perfume.visual.accent} />
        <pointLight position={[3, -2, 3]} intensity={0.5} color="#ffffff" />

        <Suspense fallback={null}>
          <Environment preset="studio" />
          <BottleMesh
            perfume={perfume}
            autoRotate={autoRotate}
            capOpen={capOpen}
            sprayCount={sprayCount}
            onTriggerSpray={handleSpray}
          />
          <ContactShadows
            position={[0, -1.68, 0]}
            opacity={0.6}
            scale={7.2}
            blur={2.5}
            far={4}
          />
        </Suspense>

        <OrbitControls
          enablePan={false}
          minDistance={3.5}
          maxDistance={7.6}
          minPolarAngle={Math.PI / 5}
          maxPolarAngle={Math.PI / 1.85}
          enableDamping
          dampingFactor={0.07}
        />
      </Canvas>

      {/* Notas flutuando quando o usuário borrifa */}
      {floatingNotes.length > 0 && (
        <div className="pointer-events-none absolute inset-x-0 top-6 flex flex-wrap justify-center gap-2 px-4 animate-pulse">
          <span className="rounded-full border border-white/20 bg-black/70 px-3 py-1 text-[11px] uppercase tracking-widest text-amber-200 backdrop-blur-md">
            1ª Borrifada: {floatingNotes.join(' • ')}
          </span>
        </div>
      )}

      {/* Barra de controles táteis flutuante */}
      <div className="absolute bottom-4 inset-x-4 flex flex-wrap items-center justify-between gap-2">
        <span className="rounded-full border border-white/10 bg-black/60 px-3 py-1.5 text-[11px] tracking-wide text-stone-400 backdrop-blur-md">
          Arraste 360° • Clique no frasco para borrifar
        </span>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setCapOpen((v) => !v)}
            className="rounded-full border border-white/15 bg-black/70 px-3.5 py-1.5 text-xs font-medium text-stone-200 backdrop-blur-md transition hover:border-white/35 hover:text-white"
          >
            {capOpen ? 'Fechar tampa' : 'Abrir tampa'}
          </button>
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
