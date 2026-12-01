function disposeMaterial(material) {
  if (!material || typeof material.dispose !== 'function') return;
  for (const key of ['map', 'alphaMap', 'aoMap', 'bumpMap', 'emissiveMap', 'normalMap', 'roughnessMap', 'metalnessMap']) {
    if (material[key] && typeof material[key].dispose === 'function') material[key].dispose();
  }
  material.dispose();
}

export function disposeObject3D(root) {
  if (!root || typeof root.traverse !== 'function') return;
  root.traverse((object) => {
    if (object.geometry && typeof object.geometry.dispose === 'function') object.geometry.dispose();
    if (Array.isArray(object.material)) object.material.forEach(disposeMaterial);
    else disposeMaterial(object.material);
  });
}
