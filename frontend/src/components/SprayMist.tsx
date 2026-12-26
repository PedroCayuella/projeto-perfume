import { useEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

/** Cria uma textura radial ultra-suave (sem borda dura) para parecer névoa real de aerosol */
function createMistSpriteTexture(): THREE.CanvasTexture {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;

  const grad = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255, 255, 255, 1)');
  grad.addColorStop(0.28, 'rgba(255, 255, 255, 0.55)');
  grad.addColorStop(0.62, 'rgba(255, 255, 255, 0.14)');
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
 * Sistema de partículas volumétrico realista em duas camadas:
 * 1) 520 micro-gotículas luminosas em cone atomizado de alta velocidade inicial + desaceleração no ar
 * 2) 40 nuvens suaves de vapor translúcido que expandem e dissipam
 */
export function SprayMist({ sprayCount, color }: SprayMistProps) {
  const dropletsCount = 520;
  const vaporCount = 45;

  const dropletsRef = useRef<THREE.Points>(null);
  const vaporRef = useRef<THREE.Points>(null);
  const flashLightRef = useRef<THREE.PointLight>(null);

  const mistTexture = useMemo(() => createMistSpriteTexture(), []);
  useEffect(() => () => mistTexture.dispose(), [mistTexture]);

  const dropletState = useRef(
    Array.from({ length: dropletsCount }, () => ({
      pos: new THREE.Vector3(0, -50, 0),
      vel: new THREE.Vector3(),
      age: 99,
      life: 1,
    }))
  );

  const vaporState = useRef(
    Array.from({ length: vaporCount }, () => ({
      pos: new THREE.Vector3(0, -50, 0),
      vel: new THREE.Vector3(),
      age: 99,
      life: 1,
    }))
  );

  const flashIntensity = useRef(0);

  const dropletPositions = useMemo(() => new Float32Array(dropletsCount * 3), []);
  const vaporPositions = useMemo(() => new Float32Array(vaporCount * 3), []);

  useEffect(() => {
    if (sprayCount === 0) return;
    flashIntensity.current = 3.2;

    // Dispara micro-gotículas em cone realista saindo do bico (0, 1.66, 0.22)
    for (let i = 0; i < dropletsCount; i++) {
      const p = dropletState.current[i];
      const angle = Math.random() * Math.PI * 2;
      // Cone mais concentrado no centro, mais difuso nas bordas
      const spread = Math.pow(Math.random(), 0.7) * 1.15;
      const speed = 2.4 + Math.random() * 3.8;

      p.pos.set(
        (Math.random() - 0.5) * 0.03,
        1.65 + (Math.random() - 0.5) * 0.03,
        0.23
      );
      p.vel.set(
        Math.cos(angle) * spread * (speed * 0.34),
        Math.sin(angle) * spread * (speed * 0.32) + 0.35 + Math.random() * 0.35,
        speed
      );
      p.age = 0;
      p.life = 0.55 + Math.random() * 0.95;
    }

    // Dispara nuvem suave de vapor que expande e flutua
    for (let i = 0; i < vaporCount; i++) {
      const v = vaporState.current[i];
      const angle = Math.random() * Math.PI * 2;
      const spread = Math.random() * 0.75;
      const speed = 1.6 + Math.random() * 2.1;

      v.pos.set(0, 1.65, 0.28);
      v.vel.set(
        Math.cos(angle) * spread,
        Math.sin(angle) * spread * 0.7 + 0.38,
        speed
      );
      v.age = 0;
      v.life = 0.85 + Math.random() * 0.9;
    }
  }, [sprayCount]);

  useFrame((_, rawDelta) => {
    const delta = Math.min(rawDelta, 0.05);

    // Flash suave na luz da névoa ao borrifar
    if (flashLightRef.current) {
      flashIntensity.current = Math.max(0, flashIntensity.current - delta * 6.5);
      flashLightRef.current.intensity = flashIntensity.current;
    }

    // Atualiza micro-gotículas
    if (dropletsRef.current) {
      const attr = dropletsRef.current.geometry.attributes.position as THREE.BufferAttribute;
      let activeAny = false;

      for (let i = 0; i < dropletsCount; i++) {
        const p = dropletState.current[i];
        if (p.age < p.life) {
          activeAny = true;
          p.age += delta;
          // Arrasto forte do ar (típico de aerosol real!) + leve flutuação ascendente
          const drag = Math.exp(-3.4 * delta);
          p.vel.multiplyScalar(drag);
          p.vel.y += 0.08 * delta;
          p.pos.addScaledVector(p.vel, delta);

          attr.setXYZ(i, p.pos.x, p.pos.y, p.pos.z);
        } else {
          attr.setXYZ(i, 0, -50, 0);
        }
      }
      if (activeAny || sprayCount > 0) {
        attr.needsUpdate = true;
      }
      const mat = dropletsRef.current.material as THREE.PointsMaterial;
      // Opacidade acompanha o ciclo de vida médio
      const avgProgress = Math.min(1, dropletState.current[0].age / dropletState.current[0].life);
      mat.opacity = avgProgress < 1 ? Math.sin(Math.min(1, avgProgress) * Math.PI) * 0.9 : 0;
    }

    // Atualiza vapor difuso
    if (vaporRef.current) {
      const attr = vaporRef.current.geometry.attributes.position as THREE.BufferAttribute;
      let activeAny = false;

      for (let i = 0; i < vaporCount; i++) {
        const v = vaporState.current[i];
        if (v.age < v.life) {
          activeAny = true;
          v.age += delta;
          const drag = Math.exp(-2.8 * delta);
          v.vel.multiplyScalar(drag);
          v.vel.y += 0.14 * delta;
          v.pos.addScaledVector(v.vel, delta);
          attr.setXYZ(i, v.pos.x, v.pos.y, v.pos.z);
        } else {
          attr.setXYZ(i, 0, -50, 0);
        }
      }
      if (activeAny || sprayCount > 0) {
        attr.needsUpdate = true;
      }
      const mat = vaporRef.current.material as THREE.PointsMaterial;
      const avgProgress = Math.min(1, vaporState.current[0].age / vaporState.current[0].life);
      mat.opacity = avgProgress < 1 ? Math.sin(Math.min(1, avgProgress) * Math.PI) * 0.28 : 0;
    }
  });

  return (
    <group>
      {/* Luz pontual sutil que ilumina o jato ao borrifar */}
      <pointLight
        ref={flashLightRef}
        position={[0, 1.75, 0.95]}
        intensity={0}
        distance={3.5}
        color={color}
      />

      {/* Camada 1: Micro-gotículas brilhantes */}
      <points ref={dropletsRef}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            args={[dropletPositions, 3]}
          />
        </bufferGeometry>
        <pointsMaterial
          map={mistTexture}
          color="#fffaf0"
          size={0.095}
          transparent
          opacity={0}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          sizeAttenuation
        />
      </points>

      {/* Camada 2: Vapor volumétrico colorido */}
      <points ref={vaporRef}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            args={[vaporPositions, 3]}
          />
        </bufferGeometry>
        <pointsMaterial
          map={mistTexture}
          color={color}
          size={0.72}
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
