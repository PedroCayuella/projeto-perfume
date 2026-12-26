import { useEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

function createMistTexture(): THREE.CanvasTexture {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;

  const grad = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255, 255, 255, 1)');
  grad.addColorStop(0.25, 'rgba(255, 255, 255, 0.72)');
  grad.addColorStop(0.55, 'rgba(255, 255, 255, 0.22)');
  grad.addColorStop(1, 'rgba(255, 255, 255, 0)');

  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

interface SprayMistProps {
  sprayCount: number;
  color: string;
}

/**
 * Jato de borrifada 3D realista (visível em perfil sobre o fundo escuro):
 * - frustumCulled={false} + renderOrder alto (nunca some atrás do vidro físico)
 * - 600 micro-gotículas brilhantes + 65 nuvens de vapor volumétrico
 */
export function SprayMist({ sprayCount, color }: SprayMistProps) {
  const dropletsCount = 600;
  const vaporCount = 65;

  const dropletsRef = useRef<THREE.Points>(null);
  const vaporRef = useRef<THREE.Points>(null);
  const flashLightRef = useRef<THREE.PointLight>(null);

  const mistTexture = useMemo(() => createMistTexture(), []);
  useEffect(() => () => mistTexture.dispose(), [mistTexture]);

  const sprayElapsed = useRef(99);
  const totalDuration = 1.65;

  const dropletData = useRef(
    Array.from({ length: dropletsCount }, () => ({
      pos: new THREE.Vector3(0, -100, 0),
      vel: new THREE.Vector3(),
      delay: 0,
      life: 1,
    }))
  );

  const vaporData = useRef(
    Array.from({ length: vaporCount }, () => ({
      pos: new THREE.Vector3(0, -100, 0),
      vel: new THREE.Vector3(),
      delay: 0,
      life: 1,
    }))
  );

  const dropletPositions = useMemo(() => {
    const arr = new Float32Array(dropletsCount * 3);
    for (let i = 0; i < dropletsCount; i++) arr[i * 3 + 1] = -100;
    return arr;
  }, []);

  const vaporPositions = useMemo(() => {
    const arr = new Float32Array(vaporCount * 3);
    for (let i = 0; i < vaporCount; i++) arr[i * 3 + 1] = -100;
    return arr;
  }, []);

  useEffect(() => {
    if (sprayCount === 0) return;
    sprayElapsed.current = 0;

    // Direção principal do bico (+Z do frasco, que ao alinhar em perfil aponta para frente-direita da câmera)
    for (let i = 0; i < dropletsCount; i++) {
      const p = dropletData.current[i];
      const theta = Math.random() * Math.PI * 2;
      const cone = Math.pow(Math.random(), 0.75) * 0.48;
      const speed = 2.8 + Math.random() * 4.4;

      p.pos.set(0, 1.65, 0.23);
      p.vel.set(
        Math.cos(theta) * cone * speed,
        Math.sin(theta) * cone * speed + 0.45 + Math.random() * 0.3,
        speed
      );
      p.delay = Math.random() * 0.14;
      p.life = 0.75 + Math.random() * 0.85;
    }

    for (let i = 0; i < vaporCount; i++) {
      const v = vaporData.current[i];
      const theta = Math.random() * Math.PI * 2;
      const cone = Math.random() * 0.36;
      const speed = 2.1 + Math.random() * 2.6;

      v.pos.set(0, 1.65, 0.26);
      v.vel.set(
        Math.cos(theta) * cone * speed,
        Math.sin(theta) * cone * speed + 0.42,
        speed
      );
      v.delay = Math.random() * 0.12;
      v.life = 0.95 + Math.random() * 0.7;
    }
  }, [sprayCount]);

  useFrame((_, rawDelta) => {
    const delta = Math.min(rawDelta, 0.05);
    if (sprayElapsed.current > totalDuration + 0.2) return;

    sprayElapsed.current += delta;
    const t = sprayElapsed.current;

    if (flashLightRef.current) {
      const flash = t < 0.28 ? Math.sin((t / 0.28) * Math.PI) * 4.5 : 0;
      flashLightRef.current.intensity = flash;
    }

    if (dropletsRef.current) {
      const attr = dropletsRef.current.geometry.attributes.position as THREE.BufferAttribute;
      for (let i = 0; i < dropletsCount; i++) {
        const p = dropletData.current[i];
        const age = t - p.delay;
        if (age > 0 && age < p.life) {
          const drag = Math.exp(-3.1 * delta);
          p.vel.multiplyScalar(drag);
          p.vel.y += 0.12 * delta;
          p.pos.addScaledVector(p.vel, delta);
          attr.setXYZ(i, p.pos.x, p.pos.y, p.pos.z);
        } else {
          attr.setXYZ(i, 0, -100, 0);
        }
      }
      attr.needsUpdate = true;

      const mat = dropletsRef.current.material as THREE.PointsMaterial;
      const norm = Math.min(1, t / totalDuration);
      mat.opacity = norm < 1 ? Math.pow(Math.sin(norm * Math.PI), 0.55) * 0.95 : 0;
    }

    if (vaporRef.current) {
      const attr = vaporRef.current.geometry.attributes.position as THREE.BufferAttribute;
      for (let i = 0; i < vaporCount; i++) {
        const v = vaporData.current[i];
        const age = t - v.delay;
        if (age > 0 && age < v.life) {
          const drag = Math.exp(-2.6 * delta);
          v.vel.multiplyScalar(drag);
          v.vel.y += 0.18 * delta;
          v.pos.addScaledVector(v.vel, delta);
          attr.setXYZ(i, v.pos.x, v.pos.y, v.pos.z);
        } else {
          attr.setXYZ(i, 0, -100, 0);
        }
      }
      attr.needsUpdate = true;

      const mat = vaporRef.current.material as THREE.PointsMaterial;
      const norm = Math.min(1, t / totalDuration);
      mat.opacity = norm < 1 ? Math.pow(Math.sin(norm * Math.PI), 0.7) * 0.36 : 0;
    }
  });

  return (
    <group>
      <pointLight
        ref={flashLightRef}
        position={[0, 1.72, 0.9]}
        intensity={0}
        distance={4.2}
        color="#fff4df"
      />

      {/* Micro-gotículas luminosas (alta visibilidade, sem frustum culling) */}
      <points ref={dropletsRef} frustumCulled={false} renderOrder={25}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[dropletPositions, 3]} />
        </bufferGeometry>
        <pointsMaterial
          map={mistTexture}
          color="#ffffff"
          size={0.22}
          transparent
          opacity={0}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          sizeAttenuation
        />
      </points>

      {/* Nuvem de vapor suave na cor do perfume */}
      <points ref={vaporRef} frustumCulled={false} renderOrder={24}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[vaporPositions, 3]} />
        </bufferGeometry>
        <pointsMaterial
          map={mistTexture}
          color={color}
          size={1.05}
          transparent
          opacity={0}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          sizeAttenuation
        />
      </points>
    </group>
  );
}
