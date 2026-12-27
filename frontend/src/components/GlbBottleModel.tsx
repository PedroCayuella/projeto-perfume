import { useMemo } from 'react';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';

interface GlbBottleModelProps {
  modelUrl: string;
  onTriggerSpray: () => void;
}

/**
 * Carrega modelos 3D profissionais (.glb) exportados do Blender,
 * preservando materiais PBR reais (vidro com refração, metal, fosco e letras em relevo 3D),
 * enquadrando automaticamente sobre o pedestal do estúdio.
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
    const targetHeight = 2.48;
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
          const mat = (mesh.material as THREE.MeshStandardMaterial).clone();
          mat.envMapIntensity = 1.45;
          mesh.material = mat;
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
