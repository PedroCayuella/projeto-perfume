import { useMemo } from 'react';
import { RoundedBox } from '@react-three/drei';
import * as THREE from 'three';
import type { Perfume } from '../types';

export type BottleArchetype =
  | 'malbec'
  | 'kaiak'
  | 'essencial'
  | 'libre'
  | 'shalimar'
  | 'apothecary'
  | 'faceted';

/** Escolhe o arquétipo 3D mais fiel ao frasco real com base no nome, marca e silhueta */
export function resolveBottleArchetype(perfume: Perfume): BottleArchetype {
  const name = perfume.name.toLowerCase();
  const house = perfume.house.toLowerCase();

  if (name.includes('malbec')) return 'malbec';
  if (name.includes('kaiak') || name.includes('quasar') || name.includes('uomini')) return 'kaiak';
  if (name.includes('essencial') || name.includes('zaad') || name.includes('homem')) return 'essencial';
  if (name.includes('libre') || house.includes('yves saint laurent') || house.includes('tom ford')) return 'libre';
  if (name.includes('shalimar') || house.includes('guerlain')) return 'shalimar';
  if (
    name.includes('lily') ||
    name.includes('luna') ||
    name.includes('floratta') ||
    name.includes('la vie') ||
    house.includes('eudora') ||
    house.includes('valentino') ||
    perfume.visual.shape === 'rounded'
  ) {
    return 'faceted';
  }
  if (
    house.includes('byredo') ||
    house.includes('le labo') ||
    house.includes('diptyque') ||
    house.includes('jo malone') ||
    perfume.visual.shape === 'cylindrical'
  ) {
    return 'apothecary';
  }
  return 'essencial';
}

/** Resolve cores reais para frascos icônicos (ex: Malbec Black/Bleu, Kaiak Aero, Essencial Oud) */
export function resolveBottlePalette(perfume: Perfume, archetype: BottleArchetype) {
  const name = perfume.name.toLowerCase();
  let glassTint = '#ffffff';
  let liquid = perfume.visual.liquid;
  let metal = perfume.visual.metal;
  let capColor = '#161413';
  let labelBg = '#f6f1e7';
  let labelText = '#161310';

  if (archetype === 'malbec') {
    if (name.includes('black') || name.includes('noir')) {
      glassTint = '#2b2523';
      liquid = '#3b1d12';
      metal = '#c9a35b';
      capColor = '#111010';
      labelBg = '#141211';
      labelText = '#e8cfa0';
    } else if (name.includes('bleu')) {
      glassTint = '#7eb2d6';
      liquid = '#1a5a8a';
      metal = '#cfd8e0';
      capColor = '#0f2336';
      labelBg = '#0f1c29';
      labelText = '#d8ebfa';
    } else if (name.includes('flame') || name.includes('magnetic') || name.includes('absoluto')) {
      glassTint = '#6b221a';
      liquid = '#7a1c14';
      metal = '#d4af37';
      capColor = '#1a1210';
      labelBg = '#1b1110';
      labelText = '#f0d399';
    } else {
      glassTint = '#7d2f22';
      liquid = '#6e2317';
      metal = '#c8a15a';
      capColor = '#1c1512';
      labelBg = '#1a1310';
      labelText = '#ebd3a7';
    }
  } else if (archetype === 'kaiak') {
    glassTint = name.includes('urbe') || name.includes('extremo') ? '#8796a3' : '#9ad0e6';
    liquid = name.includes('aero') ? '#3b9ec4' : '#2d7fa3';
    metal = '#d4dce3';
    capColor = '#183447';
    labelBg = '#102230';
    labelText = '#e2f3fc';
  } else if (archetype === 'essencial') {
    glassTint = '#fff8ee';
    liquid = name.includes('oud') ? '#7d3f16' : perfume.visual.liquid;
    metal = '#d4af37';
    capColor = '#1b1714';
  } else if (archetype === 'libre') {
    glassTint = '#ffffff';
    liquid = '#e2aa54';
    metal = '#dfb85c';
    capColor = '#121110';
  } else if (archetype === 'shalimar') {
    glassTint = '#fff9f0';
    liquid = '#d9983b';
    metal = '#d4af37';
    capColor = '#1c3b6e';
  }

  return { glassTint, liquid, metal, capColor, labelBg, labelText };
}

/** Cria textura nítida do rótulo com contraste adaptado ao frasco */
export function createBottleLabelTexture(
  perfume: Perfume,
  labelBg: string,
  labelText: string,
  accent: string
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 640;
  const ctx = canvas.getContext('2d')!;

  ctx.fillStyle = labelBg;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.strokeStyle = accent;
  ctx.globalAlpha = 0.65;
  ctx.lineWidth = 3;
  ctx.strokeRect(24, 24, canvas.width - 48, canvas.height - 48);
  ctx.lineWidth = 1;
  ctx.strokeRect(36, 36, canvas.width - 72, canvas.height - 72);
  ctx.globalAlpha = 1;

  ctx.fillStyle = accent;
  ctx.font = '600 21px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.fillText(perfume.house.toUpperCase().slice(0, 26), canvas.width / 2, 128);

  ctx.fillRect(canvas.width / 2 - 44, 154, 88, 2.5);

  ctx.fillStyle = labelText;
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

  ctx.fillStyle = accent;
  ctx.font = 'italic 22px Georgia, serif';
  ctx.fillText(perfume.family_pt, canvas.width / 2, 466);

  ctx.fillStyle = labelText;
  ctx.globalAlpha = 0.85;
  ctx.font = '600 18px system-ui, sans-serif';
  ctx.fillText(perfume.concentration_label.toUpperCase(), canvas.width / 2, 535);
  ctx.globalAlpha = 0.55;
  ctx.font = '500 16px system-ui, sans-serif';
  ctx.fillText('100 ML  •  3.4 FL.OZ', canvas.width / 2, 574);
  ctx.globalAlpha = 1;

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

/** Constrói geometria revolucionada (LatheGeometry) suave para frascos orgânicos/esculturais */
function buildLatheGeometry(points: [number, number][], segments = 64): THREE.LatheGeometry {
  const vecs = points.map(([r, y]) => new THREE.Vector2(r, y));
  const geo = new THREE.LatheGeometry(vecs, segments);
  geo.computeVertexNormals();
  return geo;
}

interface BottleBodyProps {
  archetype: BottleArchetype;
  glassTint: string;
  liquid: string;
  metal: string;
  labelTexture: THREE.CanvasTexture;
}

export function BottleBody({ archetype, glassTint, liquid, metal, labelTexture }: BottleBodyProps) {
  const geometries = useMemo(() => {
    // 1. Malbec: corpo orgânico acinturado estilo garrafa de vinho / barril de carvalho
    const malbecOuter = buildLatheGeometry([
      [0.0, -1.18],
      [0.72, -1.18],
      [0.78, -1.05],
      [0.74, -0.55],
      [0.88, 0.35],
      [0.86, 0.78],
      [0.64, 1.08],
      [0.34, 1.2],
      [0.3, 1.32],
    ]);
    const malbecInner = buildLatheGeometry([
      [0.0, -0.92],
      [0.64, -0.92],
      [0.62, -0.45],
      [0.75, 0.32],
      [0.7, 0.65],
      [0.0, 0.65],
    ]);

    // 2. Apotecário (Byredo / Le Labo): cilindro espesso com ombro arredondado autêntico
    const apothOuter = buildLatheGeometry([
      [0.0, -1.18],
      [0.86, -1.18],
      [0.92, -1.08],
      [0.92, 0.72],
      [0.82, 0.98],
      [0.54, 1.15],
      [0.31, 1.22],
      [0.31, 1.34],
    ]);
    const apothInner = buildLatheGeometry([
      [0.0, -0.94],
      [0.79, -0.94],
      [0.79, 0.65],
      [0.0, 0.65],
    ]);

    // 3. Shalimar: silhueta escultural em pedestal francês
    const shalimarOuter = buildLatheGeometry([
      [0.0, -1.18],
      [0.64, -1.18],
      [0.58, -1.02],
      [0.38, -0.88],
      [0.92, -0.35],
      [0.96, 0.32],
      [0.76, 0.88],
      [0.36, 1.16],
      [0.3, 1.32],
    ]);
    const shalimarInner = buildLatheGeometry([
      [0.0, -0.76],
      [0.45, -0.74],
      [0.79, -0.3],
      [0.81, 0.3],
      [0.66, 0.62],
      [0.0, 0.62],
    ]);

    // 4. Facetado / Joia (Lily, Luna, Floratta, Eudora, Valentino): 10 faces lapidadas!
    const facetedOuter = buildLatheGeometry(
      [
        [0.0, -1.16],
        [0.74, -1.16],
        [0.96, -0.58],
        [0.96, 0.42],
        [0.72, 0.96],
        [0.32, 1.2],
        [0.3, 1.32],
      ],
      10
    );
    const facetedInner = buildLatheGeometry(
      [
        [0.0, -0.9],
        [0.64, -0.9],
        [0.82, -0.45],
        [0.82, 0.4],
        [0.66, 0.66],
        [0.0, 0.66],
      ],
      10
    );

    return {
      malbecOuter,
      malbecInner,
      apothOuter,
      apothInner,
      shalimarOuter,
      shalimarInner,
      facetedOuter,
      facetedInner,
    };
  }, []);

  const glassProps = {
    color: glassTint,
    transmission: glassTint === '#ffffff' || glassTint === '#fff8ee' || glassTint === '#fff9f0' ? 0.95 : 0.78,
    opacity: 1,
    transparent: true,
    roughness: 0.035,
    ior: 1.52,
    thickness: 1.1,
    clearcoat: 1,
    clearcoatRoughness: 0.03,
    reflectivity: 0.95,
    attenuationColor: new THREE.Color(liquid),
    attenuationDistance: 2.2,
  };

  const liquidProps = {
    color: liquid,
    transmission: 0.48,
    transparent: true,
    opacity: 0.92,
    roughness: 0.06,
    ior: 1.36,
    thickness: 1.2,
  };

  if (archetype === 'malbec') {
    return (
      <group>
        <mesh geometry={geometries.malbecOuter} castShadow receiveShadow scale={[1.05, 1, 0.72]}>
          <meshPhysicalMaterial {...glassProps} />
        </mesh>
        <mesh geometry={geometries.malbecInner} scale={[1.05, 1, 0.72]}>
          <meshPhysicalMaterial {...liquidProps} />
        </mesh>
        {/* Placa metálica + rótulo frontal encaixado no contorno */}
        <mesh position={[0, -0.02, 0.625]}>
          <planeGeometry args={[1.05, 1.28]} />
          <meshStandardMaterial map={labelTexture} roughness={0.45} metalness={0.18} />
        </mesh>
        {/* Detalhe metálico nos ombros */}
        <mesh position={[0, 1.18, 0]} scale={[1.02, 1, 0.74]}>
          <cylinderGeometry args={[0.42, 0.56, 0.16, 48]} />
          <meshStandardMaterial color={metal} metalness={0.9} roughness={0.22} />
        </mesh>
      </group>
    );
  }

  if (archetype === 'apothecary') {
    return (
      <group>
        <mesh geometry={geometries.apothOuter} castShadow receiveShadow>
          <meshPhysicalMaterial {...glassProps} />
        </mesh>
        <mesh geometry={geometries.apothInner}>
          <meshPhysicalMaterial {...liquidProps} />
        </mesh>
        <mesh position={[0, -0.08, 0]}>
          <cylinderGeometry args={[0.926, 0.926, 1.34, 64, 1, true, -0.62, 1.24]} />
          <meshStandardMaterial map={labelTexture} roughness={0.72} metalness={0.02} />
        </mesh>
      </group>
    );
  }

  if (archetype === 'shalimar') {
    return (
      <group>
        <mesh geometry={geometries.shalimarOuter} castShadow receiveShadow scale={[1.08, 1, 0.68]}>
          <meshPhysicalMaterial {...glassProps} />
        </mesh>
        <mesh geometry={geometries.shalimarInner} scale={[1.08, 1, 0.68]}>
          <meshPhysicalMaterial {...liquidProps} />
        </mesh>
        <mesh position={[0, 0.04, 0.65]}>
          <planeGeometry args={[1.02, 1.18]} />
          <meshStandardMaterial map={labelTexture} roughness={0.55} metalness={0.1} />
        </mesh>
      </group>
    );
  }

  if (archetype === 'faceted') {
    return (
      <group>
        <mesh geometry={geometries.facetedOuter} castShadow receiveShadow scale={[1.04, 1, 0.78]}>
          <meshPhysicalMaterial {...glassProps} flatShading />
        </mesh>
        <mesh geometry={geometries.facetedInner} scale={[1.04, 1, 0.78]}>
          <meshPhysicalMaterial {...liquidProps} />
        </mesh>
        <mesh position={[0, -0.02, 0.735]}>
          <planeGeometry args={[0.96, 1.18]} />
          <meshStandardMaterial map={labelTexture} roughness={0.55} metalness={0.08} />
        </mesh>
      </group>
    );
  }

  if (archetype === 'kaiak') {
    return (
      <group>
        {/* Silhueta esportiva moderna com laterais texturizadas */}
        <RoundedBox args={[1.68, 2.34, 0.88]} radius={0.32} smoothness={8} castShadow receiveShadow>
          <meshPhysicalMaterial {...glassProps} />
        </RoundedBox>
        <RoundedBox args={[1.4, 1.76, 0.66]} radius={0.22} smoothness={6} position={[0, -0.15, 0]}>
          <meshPhysicalMaterial {...liquidProps} />
        </RoundedBox>
        {/* Moldura esportiva lateral */}
        <RoundedBox args={[1.76, 1.15, 0.56]} radius={0.14} smoothness={4} position={[0, 0.52, 0]}>
          <meshStandardMaterial color={metal} metalness={0.75} roughness={0.28} />
        </RoundedBox>
        <mesh position={[0, -0.06, 0.448]}>
          <planeGeometry args={[1.04, 1.3]} />
          <meshStandardMaterial map={labelTexture} roughness={0.5} metalness={0.12} />
        </mesh>
      </group>
    );
  }

  // 'libre' ou 'essencial': cristal arquitetônico pesado com faixa de alta costura
  const isLibre = archetype === 'libre';
  return (
    <group>
      <RoundedBox
        args={isLibre ? [1.68, 2.38, 0.94] : [1.86, 2.28, 1.02]}
        radius={isLibre ? 0.08 : 0.14}
        smoothness={8}
        castShadow
        receiveShadow
      >
        <meshPhysicalMaterial {...glassProps} />
      </RoundedBox>
      <RoundedBox
        args={isLibre ? [1.42, 1.78, 0.7] : [1.56, 1.72, 0.76]}
        radius={0.05}
        smoothness={6}
        position={[0, -0.14, 0]}
      >
        <meshPhysicalMaterial {...liquidProps} />
      </RoundedBox>
      {/* Base de cristal pesado */}
      <RoundedBox
        args={isLibre ? [1.58, 0.34, 0.86] : [1.76, 0.36, 0.94]}
        radius={0.04}
        position={[0, -1.02, 0]}
      >
        <meshPhysicalMaterial
          color="#ffffff"
          transmission={0.86}
          transparent
          roughness={0.05}
          ior={1.55}
          thickness={1.5}
        />
      </RoundedBox>
      {/* Faixa dourada de alta costura no pescoço/ombro (assinatura YSL Libre / Essencial) */}
      <mesh position={[0, 1.24, 0]}>
        <cylinderGeometry args={[0.38, 0.44, 0.22, 48]} />
        <meshStandardMaterial color={metal} metalness={0.96} roughness={0.14} />
      </mesh>
      <mesh position={[0, -0.02, isLibre ? 0.478 : 0.518]}>
        <planeGeometry args={[1.14, 1.42]} />
        <meshStandardMaterial map={labelTexture} roughness={0.55} metalness={0.05} />
      </mesh>
    </group>
  );
}

interface BottleCapProps {
  archetype: BottleArchetype;
  metal: string;
  capColor: string;
}

export function BottleCap({ archetype, metal, capColor }: BottleCapProps) {
  if (archetype === 'shalimar') {
    // Tampa clássica em leque/cristal
    return (
      <group>
        <mesh castShadow scale={[1.25, 1.05, 0.42]}>
          <cylinderGeometry args={[0.52, 0.28, 0.68, 24]} />
          <meshPhysicalMaterial
            color={capColor}
            transmission={0.65}
            transparent
            roughness={0.08}
            ior={1.5}
            thickness={0.7}
          />
        </mesh>
      </group>
    );
  }
  if (archetype === 'faceted') {
    // Tampa joia esférica metálica
    return (
      <mesh castShadow position={[0, 0.08, 0]}>
        <sphereGeometry args={[0.38, 32, 32]} />
        <meshStandardMaterial color={metal} metalness={0.95} roughness={0.12} />
      </mesh>
    );
  }
  if (archetype === 'apothecary' || archetype === 'malbec') {
    // Tampa cilíndrica magnética pesada (Byredo / Malbec)
    return (
      <mesh castShadow>
        <cylinderGeometry args={[0.42, 0.42, 0.62, 48]} />
        <meshStandardMaterial color={capColor} metalness={0.35} roughness={0.38} />
      </mesh>
    );
  }
  if (archetype === 'libre') {
    // Tampa preta assimétrica de alta costura
    return (
      <RoundedBox args={[0.76, 0.68, 0.68]} radius={0.05} smoothness={4} rotation={[0, 0, -0.14]} castShadow>
        <meshStandardMaterial color={capColor} metalness={0.45} roughness={0.18} />
      </RoundedBox>
    );
  }
  // Essencial / Kaiak: tampa arquitetônica chanfrada
  return (
    <RoundedBox args={[0.84, 0.6, 0.72]} radius={0.09} smoothness={4} castShadow>
      <meshStandardMaterial color={capColor} metalness={0.62} roughness={0.22} />
    </RoundedBox>
  );
}
