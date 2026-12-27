import { useEffect, useState } from 'react';
import * as THREE from 'three';

interface ReconstructedBottle {
  geometry: THREE.BufferGeometry;
  frontTexture: THREE.CanvasTexture;
  sideColor: THREE.Color;
  topY: number;
}

/**
 * Reconstrói um objeto 3D SÓLIDO REAL (altura, largura e profundidade com bordas arredondadas)
 * diretamente a partir da foto real do perfume:
 * 1) Remove o fundo branco via flood-fill nas bordas (preservando rótulos brancos internos).
 * 2) Analisa o contorno real (minX, maxX) em 56 fatias verticais da base até a tampa.
 * 3) Gera uma malha 3D volumétrica fechada (frente, verso, laterais curvas e topo/base)
 *    com profundidade proporcional e UV mapeado na frente e no verso + cor real nas laterais!
 */
function useReconstructedBottle3D(imageUrl: string): ReconstructedBottle | null {
  const [model, setModel] = useState<ReconstructedBottle | null>(null);

  useEffect(() => {
    let cancelled = false;
    let builtGeo: THREE.BufferGeometry | null = null;
    let builtTex: THREE.CanvasTexture | null = null;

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

      // 1. Flood-fill nas 4 bordas para remover fundo branco de estúdio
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
        return minC > 226 && maxC - minC < 24;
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
        data[idx * 4 + 3] = 0;
        const x = idx % w;
        const y = (idx - x) / w;
        if (x > 0) push(x - 1, y);
        if (x < w - 1) push(x + 1, y);
        if (y > 0) push(x, y - 1);
        if (y < h - 1) push(x, y + 1);
      }

      // Encontra bounding box real do frasco recortado e cor dominante das bordas
      let minY = h;
      let maxY = 0;
      let globalMinX = w;
      let globalMaxX = 0;
      let rSum = 0;
      let gSum = 0;
      let bSum = 0;
      let colorCount = 0;

      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const idx = y * w + x;
          if (!visited[idx]) {
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;
            if (x < globalMinX) globalMinX = x;
            if (x > globalMaxX) globalMaxX = x;
            const o = idx * 4;
            // Amostra cor para laterais
            if ((x + y) % 13 === 0) {
              rSum += data[o];
              gSum += data[o + 1];
              bSum += data[o + 2];
              colorCount++;
            }
          }
        }
      }

      if (maxY <= minY + 10 || globalMaxX <= globalMinX + 10) {
        return;
      }

      // 2. Recorta a imagem exatamente na bounding box do frasco (para UV 0..1 limpo!)
      const cropW = globalMaxX - globalMinX + 1;
      const cropH = maxY - minY + 1;
      const cropCanvas = document.createElement('canvas');
      cropCanvas.width = cropW;
      cropCanvas.height = cropH;
      const cropCtx = cropCanvas.getContext('2d')!;
      ctx.putImageData(imgData, 0, 0);
      cropCtx.drawImage(canvas, globalMinX, minY, cropW, cropH, 0, 0, cropW, cropH);

      // 3. Extrai o contorno da silhueta (esquerda e direita) em N fatias verticais
      const slices = 48;
      const worldHeight = 2.95;
      const worldMaxWidth = Math.min(2.35, worldHeight * (cropW / cropH));
      const halfH = worldHeight / 2;

      const leftPts: [number, number][] = [];
      const rightPts: [number, number][] = [];

      for (let i = 0; i <= slices; i++) {
        const t = i / slices; // 0 = base, 1 = topo
        const py = Math.min(maxY, Math.max(minY, Math.round(maxY - t * (cropH - 1))));
        let lx = globalMaxX;
        let rx = globalMinX;
        for (let x = globalMinX; x <= globalMaxX; x++) {
          if (!visited[py * w + x]) {
            if (x < lx) lx = x;
            if (x > rx) rx = x;
          }
        }
        if (rx <= lx) {
          lx = globalMinX + Math.floor(cropW * 0.35);
          rx = globalMaxX - Math.floor(cropW * 0.35);
        }
        const nxL = ((lx - globalMinX) / cropW - 0.5) * worldMaxWidth;
        const nxR = ((rx - globalMinX) / cropW - 0.5) * worldMaxWidth;
        const wy = -halfH + t * worldHeight;
        leftPts.push([nxL, wy]);
        rightPts.push([nxR, wy]);
      }

      // Suavização leve do contorno para remover ruído de pixel
      const smooth = (pts: [number, number][]) =>
        pts.map((pt, idx) => {
          if (idx === 0 || idx === pts.length - 1) return pt;
          const avgX = (pts[idx - 1][0] + pt[0] * 2 + pts[idx + 1][0]) / 4;
          return [avgX, pt[1]] as [number, number];
        });

      const sLeft = smooth(leftPts);
      const sRight = smooth(rightPts);

      // Monta THREE.Shape fechado seguindo o contorno real do frasco!
      const shape = new THREE.Shape();
      shape.moveTo(sLeft[0][0], sLeft[0][1]);
      for (let i = 1; i < sLeft.length; i++) {
        shape.lineTo(sLeft[i][0], sLeft[i][1]);
      }
      for (let i = sRight.length - 1; i >= 0; i--) {
        shape.lineTo(sRight[i][0], sRight[i][1]);
      }
      shape.closePath();

      // 4. Extrusão 3D com profundidade real + chanfro arredondado (altura x largura x comprimento!)
      const depth = Math.max(0.55, Math.min(0.95, worldMaxWidth * 0.46));
      const extrudeGeo = new THREE.ExtrudeGeometry(shape, {
        depth,
        bevelEnabled: true,
        bevelThickness: 0.14,
        bevelSize: 0.08,
        bevelSegments: 5,
        curveSegments: 16,
      });

      // Centraliza a profundidade em Z = 0
      extrudeGeo.translate(0, 0, -depth / 2);
      extrudeGeo.computeVertexNormals();

      // 5. Normaliza os UVs (0..1) exatamente sobre a bounding box X/Y da foto recortada!
      const posAttr = extrudeGeo.attributes.position as THREE.BufferAttribute;
      const uvAttr = extrudeGeo.attributes.uv as THREE.BufferAttribute;
      for (let i = 0; i < posAttr.count; i++) {
        const x = posAttr.getX(i);
        const y = posAttr.getY(i);
        const u = THREE.MathUtils.clamp(x / worldMaxWidth + 0.5, 0.002, 0.998);
        const v = THREE.MathUtils.clamp(y / worldHeight + 0.5, 0.002, 0.998);
        uvAttr.setXY(i, u, v);
      }
      uvAttr.needsUpdate = true;

      const tex = new THREE.CanvasTexture(cropCanvas);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 8;

      const avgColor =
        colorCount > 0
          ? new THREE.Color(rSum / colorCount / 255, gSum / colorCount / 255, bSum / colorCount / 255)
          : new THREE.Color('#2a221c');
      // Escurece sutilmente para dar aspecto de vidro espesso nas laterais
      avgColor.multiplyScalar(0.75);

      builtGeo = extrudeGeo;
      builtTex = tex;
      setModel({
        geometry: extrudeGeo,
        frontTexture: tex,
        sideColor: avgColor,
        topY: halfH,
      });
    };

    img.src = imageUrl;

    return () => {
      cancelled = true;
      if (builtGeo) builtGeo.dispose();
      if (builtTex) builtTex.dispose();
    };
  }, [imageUrl]);

  return model;
}

interface RealBottle3DMeshProps {
  imageUrl: string;
  onTriggerSpray: () => void;
}

/**
 * Modelo 3D volumétrico real (altura, largura e profundidade com bevel suave)
 * gerado a partir da própria foto do frasco! Gira em 360° completos sem parecer "papel".
 */
export function RealBottle3DMesh({ imageUrl, onTriggerSpray }: RealBottle3DMeshProps) {
  const model = useReconstructedBottle3D(imageUrl);

  if (!model) return null;

  return (
    <mesh
      geometry={model.geometry}
      position={[0, 0.22, 0]}
      castShadow
      receiveShadow
      onClick={(e) => {
        e.stopPropagation();
        onTriggerSpray();
      }}
    >
      {/* Material 0 = Frente e Verso (foto real com verniz de vidro); Material 1 = Laterais 3D de vidro espesso */}
      <meshPhysicalMaterial
        attach="material-0"
        map={model.frontTexture}
        roughness={0.14}
        metalness={0.08}
        clearcoat={1}
        clearcoatRoughness={0.05}
        reflectivity={0.95}
      />
      <meshPhysicalMaterial
        attach="material-1"
        color={model.sideColor}
        roughness={0.1}
        metalness={0.22}
        clearcoat={1}
        clearcoatRoughness={0.04}
        reflectivity={1}
      />
    </mesh>
  );
}
