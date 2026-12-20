"use client";

import { useEffect, useRef } from "react";

/**
 * Subtle Three.js ambient geometric knowledge-node field for the public landing hero ONLY.
 * Strictly follows Updated Tech Stack + Brand Guidelines v1.0:
 * - Lazy-loaded / progressive enhancement (core UI works without WebGL)
 * - Honors `prefers-reduced-motion`
 * - Uses only calm Evergreen/Teal/Mint/Citrus Lime hues
 */
export function HeroAmbientCanvas() {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) return;

    let cancelled = false;
    let frameId = 0;
    let cleanup: (() => void) | undefined;

    void (async () => {
      try {
        const THREE = await import("three");
        if (cancelled || !containerRef.current) return;

        const width = el.clientWidth || 640;
        const height = el.clientHeight || 420;
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
        camera.position.z = 8.5;

        const renderer = new THREE.WebGLRenderer({
          alpha: true,
          antialias: true,
          powerPreference: "low-power",
        });
        renderer.setSize(width, height);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
        el.appendChild(renderer.domElement);

        // Connected subtle knowledge graph nodes
        const group = new THREE.Group();
        const nodeCount = 26;
        const palette = [0x31b58d, 0x73d7b5, 0xc7ea63, 0x1b9b7a];
        const positions: InstanceType<typeof THREE.Vector3>[] = [];

        for (let i = 0; i < nodeCount; i++) {
          const theta = (i / nodeCount) * Math.PI * 2;
          const r = 2.1 + (i % 3) * 0.72;
          const x = Math.cos(theta) * r * 1.15;
          const y = Math.sin(theta * 1.3) * (r * 0.62);
          const z = Math.sin(theta * 2) * 1.1;
          positions.push(new THREE.Vector3(x, y, z));

          const geo = new THREE.SphereGeometry(0.055 + (i % 3) * 0.02, 12, 12);
          const mat = new THREE.MeshBasicMaterial({
            color: palette[i % palette.length],
            transparent: true,
            opacity: 0.78,
          });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.position.set(x, y, z);
          group.add(mesh);
        }

        // Subtle connecting edges
        const linePoints: number[] = [];
        for (let i = 0; i < positions.length; i++) {
          for (let j = i + 1; j < positions.length; j++) {
            if (positions[i].distanceTo(positions[j]) < 2.15) {
              linePoints.push(
                positions[i].x,
                positions[i].y,
                positions[i].z,
                positions[j].x,
                positions[j].y,
                positions[j].z
              );
            }
          }
        }
        const lineGeo = new THREE.BufferGeometry();
        lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(linePoints, 3));
        const lineMat = new THREE.LineBasicMaterial({
          color: 0x73d7b5,
          transparent: true,
          opacity: 0.24,
        });
        group.add(new THREE.LineSegments(lineGeo, lineMat));

        // Central wireframe diamond representing Kivo's knowledge core
        const coreGeo = new THREE.OctahedronGeometry(0.75, 0);
        const coreMat = new THREE.MeshBasicMaterial({
          color: 0xc7ea63,
          wireframe: true,
          transparent: true,
          opacity: 0.34,
        });
        const coreMesh = new THREE.Mesh(coreGeo, coreMat);
        group.add(coreMesh);

        scene.add(group);

        const onResize = () => {
          if (!el) return;
          const w = el.clientWidth || 640;
          const h = el.clientHeight || 420;
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        };
        window.addEventListener("resize", onResize);

        const animate = () => {
          if (cancelled) return;
          group.rotation.y += 0.0018;
          group.rotation.x = Math.sin(Date.now() * 0.00025) * 0.08;
          coreMesh.rotation.y -= 0.003;
          renderer.render(scene, camera);
          frameId = window.requestAnimationFrame(animate);
        };
        animate();

        cleanup = () => {
          window.removeEventListener("resize", onResize);
          window.cancelAnimationFrame(frameId);
          renderer.dispose();
          if (renderer.domElement.parentNode === el) {
            el.removeChild(renderer.domElement);
          }
        };
      } catch {
        // Silently degrade if WebGL is unavailable in headless/low-end browsers
      }
    })();

    return () => {
      cancelled = true;
      cleanup?.();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="kivo-hero-canvas-mask pointer-events-none absolute inset-0 overflow-hidden opacity-60"
    />
  );
}
