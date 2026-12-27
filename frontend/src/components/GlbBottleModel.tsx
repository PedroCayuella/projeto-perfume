import { useMemo } from 'react';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';

interface GlbBottleModelProps {
  modelUrl: string;
  onTriggerSpray: () => void;
}

/**
 * Carrega um modelo 3D real (.glb) gerado pelo Hunyuan3D-2mini,
 * ajusta a escala para respirar perfeitamente sobre o pedestal,
 * suaviza artefatos de UV nas laterais e ativa reflexos PBR de vidro!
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
    // Altura elegante que deixa o frasco inteiro centralizado entre os botões e o pedestal
    const targetHeight = 2.42;
    const scale = targetHeight / (size.y || maxDim);

    clone.scale.setScalar(scale);
    // Apoia a base exatamente na superfície do pedestal (y = -1.65 em coordenadas do palco, grupo em -0.38 -> local -1.24)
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

        // Suaviza listras horizontais nas laterais puxando UVs rasantes para a borda interna limpa
        const geom = mesh.geometry;
        const pos = geom.attributes.position;
        const norm = geom.attributes.normal;
        const uv = geom.attributes.uv;
        if (pos && norm && uv) {
          const newUv = uv.clone();
          for (let i = 0; i < pos.count; i++) {
            const nx = Math.abs(norm.getX(i));
            const nz = Math.abs(norm.getZ(i));
            // Se a face aponta muito para o lado (normal X >> Z), usa uma faixa limpa perto da borda do corpo
            if (nx > nz * 1.45) {
              const uVal = newUv.getX(i);
              newUv.setX(i, uVal < 0.5 ? 0.14 : 0.86);
            }
          }
          geom.setAttribute('uv', newUv);
        }

        if (mesh.material) {
          const mat = (mesh.material as THREE.MeshStandardMaterial).clone();
          mat.roughness = 0.16;
          mat.metalness = 0.14;
          mat.envMapIntensity = 1.35;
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
