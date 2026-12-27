import { useEffect, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';

interface GlbBottleModelProps {
  modelUrl: string;
  capOpen?: boolean;
  sprayCount?: number;
  onTriggerSpray: () => void;
}

/**
 * Carrega modelos 3D profissionais (.glb) exportados do Blender:
 * - Preserva materiais PBR reais (vidro com refração, metal, fosco e letras em relevo 3D)
 * - Anima a tampa real (`Tampa_Frasco`) abrindo e fechando suavemente!
 * - Anima a válvula real (`Valvula_Borrifador`) escondida sob a tampa afundando ao borrifar!
 */
export function GlbBottleModel({
  modelUrl,
  capOpen = false,
  sprayCount = 0,
  onTriggerSpray,
}: GlbBottleModelProps) {
  const { scene } = useGLTF(modelUrl);
  const pressAnim = useRef(0);

  useEffect(() => {
    if (sprayCount > 0) {
      pressAnim.current = 1;
    }
  }, [sprayCount]);

  const { normalized, capObj, capBasePos, valveObj, valveBaseY } = useMemo(() => {
    const clone = scene.clone(true);
    const box = new THREE.Box3().setFromObject(clone);
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);

    const maxDim = Math.max(size.x, size.y, size.z) || 1;
    const targetHeight = 2.48;
    const scale = targetHeight / (size.y || maxDim);

    clone.scale.setScalar(scale);
    clone.position.set(
      -center.x * scale,
      -box.min.y * scale - 1.24,
      -center.z * scale
    );

    let foundCap: THREE.Object3D | null = null;
    let foundValve: THREE.Object3D | null = null;

    clone.traverse((child) => {
      if (child.name.includes('Tampa_Frasco') || child.name.includes('Tampa_Malbec')) {
        foundCap = child;
      }
      if (child.name.includes('Valvula_Borrifador')) {
        foundValve = child;
      }
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        if (mesh.material && 'envMapIntensity' in mesh.material) {
          const mat = (mesh.material as THREE.MeshStandardMaterial).clone();
          mat.envMapIntensity = 1.45;
          mesh.material = mat;
        }
      }
    });

    const capPos = foundCap ? (foundCap as THREE.Object3D).position.clone() : new THREE.Vector3();
    const valveY = foundValve ? (foundValve as THREE.Object3D).position.y : 0;

    return {
      normalized: clone,
      capObj: foundCap as THREE.Object3D | null,
      capBasePos: capPos,
      valveObj: foundValve as THREE.Object3D | null,
      valveBaseY: valveY,
    };
  }, [scene]);

  useFrame((_, rawDelta) => {
    const delta = Math.min(rawDelta, 0.05);

    if (capObj) {
      const targetY = capOpen ? capBasePos.y + 0.72 : capBasePos.y;
      const targetX = capOpen ? capBasePos.x + 0.42 : capBasePos.x;
      const targetRotZ = capOpen ? -0.35 : 0;
      capObj.position.y = THREE.MathUtils.lerp(capObj.position.y, targetY, delta * 7);
      capObj.position.x = THREE.MathUtils.lerp(capObj.position.x, targetX, delta * 7);
      capObj.rotation.z = THREE.MathUtils.lerp(capObj.rotation.z, targetRotZ, delta * 7);
    }

    if (valveObj) {
      if (pressAnim.current > 0) {
        pressAnim.current = Math.max(0, pressAnim.current - delta * 4.5);
      }
      const offset = Math.sin(pressAnim.current * Math.PI) * 0.06;
      valveObj.position.y = valveBaseY - offset;
    }
  });

  return (
    <primitive
      object={normalized}
      onClick={(e: { stopPropagation: () => void }) => {
        e.stopPropagation();
        onTriggerSpray();
      }}
    />
  );
}
