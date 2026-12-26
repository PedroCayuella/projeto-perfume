import { useEffect, useState } from 'react';
import * as THREE from 'three';

/**
 * Carrega a foto real do frasco e remove automaticamente o fundo branco de estúdio
 * via flood-fill suave a partir das bordas (mantendo intactos rótulos brancos internos!).
 */
function useCutoutTexture(imageUrl: string): {
  texture: THREE.CanvasTexture | null;
  aspect: number;
} {
  const [result, setResult] = useState<{ texture: THREE.CanvasTexture | null; aspect: number }>({
    texture: null,
    aspect: 0.78,
  });

  useEffect(() => {
    let cancelled = false;
    let createdTex: THREE.CanvasTexture | null = null;

    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      if (cancelled) return;
      const w = img.naturalWidth || 500;
      const h = img.naturalHeight || 500;
      const canvas = document.createElement('canvas');
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d')!;
      ctx.drawImage(img, 0, 0, w, h);

      const imgData = ctx.getImageData(0, 0, w, h);
      const data = imgData.data;

      // Flood-fill a partir das 4 bordas removendo pixels quase brancos (fundo de estúdio)
      const visited = new Uint8Array(w * h);
      const queue = new Int32Array(w * h);
      let head = 0;
      let tail = 0;

      const isBgWhite = (idx: number) => {
        const o = idx * 4;
        const r = data[o];
        const g = data[o + 1];
        const b = data[o + 2];
        const minC = Math.min(r, g, b);
        const maxC = Math.max(r, g, b);
        return minC > 228 && maxC - minC < 22;
      };

      const push = (x: number, y: number) => {
        const idx = y * w + x;
        if (!visited[idx] && isBgWhite(idx)) {
          visited[idx] = 1;
          queue[tail++] = idx;
        }
      };

      for (let x = 0; x < w; x++) {
        push(x, 0);
        push(x, h - 1);
      }
      for (let y = 0; y < h; y++) {
        push(0, y);
        push(w - 1, y);
      }

      while (head < tail) {
        const idx = queue[head++];
        data[idx * 4 + 3] = 0; // transparente
        const x = idx % w;
        const y = (idx - x) / w;
        if (x > 0) push(x - 1, y);
        if (x < w - 1) push(x + 1, y);
        if (y > 0) push(x, y - 1);
        if (y < h - 1) push(x, y + 1);
      }

      // Suaviza 1px de borda anti-aliasing para evitar contorno serrilhado
      for (let y = 1; y < h - 1; y++) {
        for (let x = 1; x < w - 1; x++) {
          const idx = y * w + x;
          if (!visited[idx]) {
            const hasTransparentNeighbor =
              visited[idx - 1] || visited[idx + 1] || visited[idx - w] || visited[idx + w];
            if (hasTransparentNeighbor) {
              const o = idx * 4;
              const lum = (data[o] + data[o + 1] + data[o + 2]) / 3;
              if (lum > 205) {
                data[o + 3] = Math.max(0, Math.min(255, Math.round((245 - lum) * 6)));
              }
            }
          }
        }
      }

      ctx.putImageData(imgData, 0, 0);
      const tex = new THREE.CanvasTexture(canvas);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 8;
      createdTex = tex;
      setResult({ texture: tex, aspect: w / h });
    };

    img.src = imageUrl;

    return () => {
      cancelled = true;
      if (createdTex) createdTex.dispose();
    };
  }, [imageUrl]);

  return result;
}

interface RealBottlePhoto3DProps {
  imageUrl: string;
  onTriggerSpray: () => void;
}

/**
 * Exibe a foto real do frasco recortada automaticamente em 3D sobre o pedestal,
 * com reflexo suave e clique direto para borrifar!
 */
export function RealBottlePhoto3D({ imageUrl, onTriggerSpray }: RealBottlePhoto3DProps) {
  const { texture, aspect } = useCutoutTexture(imageUrl);

  if (!texture) return null;

  const height = 3.15;
  const width = Math.min(2.85, height * aspect);

  return (
    <group
      position={[0, 0.28, 0]}
      onClick={(e) => {
        e.stopPropagation();
        onTriggerSpray();
      }}
    >
      {/* Frente */}
      <mesh renderOrder={5}>
        <planeGeometry args={[width, height]} />
        <meshStandardMaterial
          map={texture}
          transparent
          alphaTest={0.05}
          roughness={0.28}
          metalness={0.08}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
}
