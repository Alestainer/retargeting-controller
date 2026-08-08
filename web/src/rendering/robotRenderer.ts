import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { Assignment } from "../core/contracts";
import {
  embodimentById,
  type EmbodimentId,
  type Vector3Tuple,
} from "../simulation/embodiments";

export class RobotRenderer {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(42, 1, 0.01, 20);
  private joints: THREE.Group[] = [];
  private materials: THREE.MeshStandardMaterial[] = [];
  private animation = 0;
  private observer: ResizeObserver;
  private axes: THREE.Vector3[];

  constructor(
    private canvas: HTMLCanvasElement,
    assignments: readonly Assignment[],
    embodimentId: EmbodimentId,
  ) {
    const embodiment = embodimentById(embodimentId);
    this.axes = embodiment.axes.map(vector3);
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.camera.position.copy(vector3(embodiment.cameraPosition));
    this.camera.lookAt(vector3(embodiment.cameraTarget));
    const controls = new OrbitControls(this.camera, canvas);
    controls.target.copy(vector3(embodiment.cameraTarget));
    controls.update();

    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x142038, 2.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.2);
    key.position.set(1, -2, 3);
    key.castShadow = true;
    this.scene.add(key);

    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(4, 4),
      new THREE.MeshStandardMaterial({ color: 0x1c2330, roughness: 0.9 }),
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    this.scene.add(floor, new THREE.GridHelper(4, 20, 0x3f4d64, 0x273246));

    const base = new THREE.Mesh(
      new THREE.CylinderGeometry(0.12, 0.12, embodimentId === "tentacle" ? 0.16 : 0.12, 32),
      new THREE.MeshStandardMaterial({ color: 0x343b48, metalness: 0.4, roughness: 0.4 }),
    );
    base.position.z = embodiment.firstJointPosition[2] / 2;
    base.castShadow = true;
    this.scene.add(base);

    let parent: THREE.Object3D = this.scene;
    embodiment.links.forEach((link, index) => {
      const vector = vector3(link);
      const joint = new THREE.Group();
      joint.position.copy(
        index === 0
          ? vector3(embodiment.firstJointPosition)
          : vector3(embodiment.links[index - 1]!),
      );
      parent.add(joint);
      this.joints.push(joint);
      const color =
        assignments.find((assignment) => assignment.targetId === `joint_${index + 1}`)?.color ??
        "#a5adba";
      const { object, material } = capsuleAlong(vector, color);
      this.materials.push(material);
      joint.add(object);
      parent = joint;
    });

    const tool = new THREE.Mesh(
      new THREE.SphereGeometry(0.055, 24, 16),
      new THREE.MeshStandardMaterial({ color: 0xf4f6fa, metalness: 0.35, roughness: 0.25 }),
    );
    tool.position.copy(vector3(embodiment.toolOffset));
    parent.add(tool);

    const cube = new THREE.Mesh(
      new THREE.BoxGeometry(0.11, 0.11, 0.11),
      new THREE.MeshStandardMaterial({ color: 0xe86f26 }),
    );
    cube.position.copy(vector3(embodiment.contextPosition));
    cube.castShadow = true;
    this.scene.add(cube);

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas);
    this.resize();
    this.loop();
  }

  setJoints(qpos: readonly number[]) {
    this.joints.forEach((joint, index) =>
      joint.setRotationFromAxisAngle(this.axes[index]!, qpos[index] ?? 0),
    );
  }

  setHighlight(targetId?: string) {
    const highlightedIndex = targetId ? Number(targetId.replace("joint_", "")) - 1 : -1;
    this.materials.forEach((material, index) => {
      const active = highlightedIndex === index;
      material.emissiveIntensity = active ? 0.9 : highlightedIndex >= 0 ? 0.025 : 0.08;
      material.opacity = active || highlightedIndex < 0 ? 1 : 0.28;
      material.transparent = highlightedIndex >= 0;
    });
  }

  private resize() {
    const width = this.canvas.clientWidth;
    const height = this.canvas.clientHeight;
    if (!width || !height) return;
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
  }

  private loop = () => {
    this.animation = requestAnimationFrame(this.loop);
    this.renderer.render(this.scene, this.camera);
  };

  dispose() {
    cancelAnimationFrame(this.animation);
    this.observer.disconnect();
    this.renderer.dispose();
  }
}

function vector3(tuple: Vector3Tuple) {
  return new THREE.Vector3(...tuple);
}

function capsuleAlong(vector: THREE.Vector3, color: string) {
  const length = vector.length();
  const object = new THREE.Group();
  const material = new THREE.MeshStandardMaterial({
    color,
    metalness: 0.3,
    roughness: 0.32,
    emissive: new THREE.Color(color),
    emissiveIntensity: 0.08,
  });
  const body = new THREE.Mesh(
    new THREE.CapsuleGeometry(0.035, Math.max(0.001, length - 0.07), 8, 16),
    material,
  );
  body.castShadow = true;
  body.position.copy(vector).multiplyScalar(0.5);
  body.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), vector.clone().normalize());
  object.add(body);
  return { object, material };
}
