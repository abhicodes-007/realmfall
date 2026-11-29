import * as THREE from 'three';

const hemp = new THREE.MeshBasicMaterial({ color: 0xc6b696 });
const shaft = new THREE.MeshBasicMaterial({ color: 0x956e43 });
const feathers = new THREE.MeshBasicMaterial({ color: 0xb2a491 });

/** Join the nocks to the drawing hand. The released arrow is drawn by the combat renderer. */
export function bowDraw(body: THREE.Group) {
  const lower = body.getObjectByName('LowerNock') as THREE.Mesh | undefined;
  const upper = body.getObjectByName('UpperNock') as THREE.Mesh | undefined;
  const rest = body.getObjectByName('ArrowRest') as THREE.Mesh | undefined;
  const string = body.getObjectByName('RestingString');
  const fingers = body.getObjectByName('Hand_R');
  if (!lower || !upper || !rest || !string || !fingers) return;

  // The exporter's bone-parented meshes have their origins at the bind origin.
  // Each nock's geometry centre gives its physical position under animation.
  function centre(mesh: THREE.Mesh) {
    mesh.geometry.computeBoundingBox();
    return mesh.geometry.boundingBox!.getCenter(new THREE.Vector3());
  }
  const anchors = [lower, upper, rest].map(mesh => ({ mesh, local: centre(mesh), position: new THREE.Vector3() }));
  const draw = new THREE.Group();
  body.add(draw);
  const segment = (radius: number, material: THREE.Material) => {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 1, 5), material);
    draw.add(mesh);
    return mesh;
  };
  const limbs = [segment(.002, hemp), segment(.002, hemp)];
  const arrow = segment(.004, shaft);
  const fletch = segment(.010, feathers);
  const up = new THREE.Vector3(0, 1, 0), delta = new THREE.Vector3();
  const hand = new THREE.Vector3(), tip = new THREE.Vector3(), feather = new THREE.Vector3();
  function span(mesh: THREE.Mesh, start: THREE.Vector3, end: THREE.Vector3) {
    delta.subVectors(end, start);
    mesh.scale.y = delta.length();
    mesh.position.copy(start).lerp(end, .5);
    mesh.quaternion.setFromUnitVectors(up, delta.normalize());
  }
  draw.visible = false;
  return (drawing: boolean) => {
    string.visible = !drawing;
    draw.visible = drawing;
    if (!drawing) return;
    for (const { mesh, local, position } of anchors) {
      body.worldToLocal(mesh.localToWorld(position.copy(local)));
    }
    body.worldToLocal(fingers.localToWorld(hand.set(0, .052, 0)));
    limbs.forEach((limb, i) => span(limb, hand, anchors[i].position));
    tip.subVectors(anchors[2].position, hand).setLength(.84).add(hand);
    span(arrow, hand, tip);
    span(fletch, hand, feather.copy(hand).lerp(tip, .09));
  };
}
