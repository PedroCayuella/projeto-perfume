import { useMemo } from 'react';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';

interface GlbBottleModelProps {
  modelUrl: string;
  onTriggerSpray: () => void;
}

/**
 * Carrega um modelo 3D real (.glb) gerado por IA (Hunyuan3D-2 / Blender),
 * normaliza automaticamente a altura e o centro sobre o pedestal,
 * ativa sombras e realça reflexos PBR!
 */
export function GlbBottleModel({ modelUrl, onTriggerSpray }: GlbBottleModelProps) {
  const { scene } = useGLTF(modelUrl);

  const normalized = useMemo(() => {
    const clone = scene.clone(true);
    const box = new THREE.Box3().setFromObject(clone);
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);

    const maxDim = Math.max(size.x, size.y, size.z) || 1;
    const targetHeight = 2.95;
    const scale = targetHeight / (size.y || maxDim);

    clone.scale.setScalar(scale);
    clone.position.set(
      -center.x * scale,
      -box.min.y * scale - 1.24,
      -center.z * scale
    );

    clone.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        if (mesh.material && 'envMapIntensity' in mesh.material) {
          (mesh.material as THREE.MeshStandardMaterial).envMapIntensity = 1.25;
        }
      }
    });

    return clone;
  }, [scene]);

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
