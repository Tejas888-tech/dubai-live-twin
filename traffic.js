/* TomTom road flow projected into the twin's local east/north coordinates. */
function createTrafficLayer({THREE, scene, origin, status, onFlow, tilesFrom = 0}) {
  const [lat0, lon0, metresNorth, metresEast] = origin;
  const loader = new THREE.TextureLoader();
  const group = new THREE.Group();
  scene.add(group);
  let key = '', enabled = false, lastRequest = '', refreshAt = 0, generation = 0;

  function dispose(mesh) {
    mesh.geometry.dispose();
    mesh.material.map.dispose();
    mesh.material.dispose();
  }

  function configure(nextKey, nextEnabled) {
    key = nextKey;
    enabled = nextEnabled;
    generation++;
    lastRequest = '';
    refreshAt = 0;
    for (const mesh of [...group.children]) {
      group.remove(mesh);
      dispose(mesh);
    }
    if (onFlow) onFlow([]);
    status(enabled ? (key ? 'Loading TomTom traffic…' : 'Enter a TomTom browser API key.') : 'Traffic layer off');
  }

  async function loadTile(z, x, y, signal) {
    const size = 2 ** z;
    const longitude = column => column / size * 360 - 180;
    const latitude = row => Math.atan(Math.sinh(Math.PI * (1 - 2 * row / size))) * 180 / Math.PI;
    const west = (longitude(x) - lon0) * metresEast;
    const east = (longitude(x + 1) - lon0) * metresEast;
    const north = (lat0 - latitude(y)) * metresNorth;
    const south = (lat0 - latitude(y + 1)) * metresNorth;
    const url = new URL(`https://api.tomtom.com/traffic/map/4/tile/flow/relative0/${z}/${x}/${y}.png`);
    url.searchParams.set('key', key);
    url.searchParams.set('tileSize', '512');
    const response = await fetch(url, {cache: 'no-cache', signal});
    if (!response.ok) throw new Error('Traffic tile request failed');
    const blob = await response.blob();
    /* keep a small copy of the tile's pixels so the simulated cars can read the live speed on each road */
    let flow = null;
    try {
      const bitmap = await createImageBitmap(blob);
      const S = 512, canvas = document.createElement('canvas');
      canvas.width = canvas.height = S;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(bitmap, 0, 0, S, S);
      if (bitmap.close) bitmap.close();
      flow = {x0: west, x1: east, z0: north, z1: south, S, data: ctx.getImageData(0, 0, S, S).data};
    } catch {}
    const objectUrl = URL.createObjectURL(blob);
    let texture;
    try {
      texture = await loader.loadAsync(objectUrl);
    } finally {
      URL.revokeObjectURL(objectUrl);
    }
    texture.encoding = THREE.sRGBEncoding;
    const mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(east - west, south - north),
      new THREE.MeshBasicMaterial({map: texture, transparent: true, alphaTest: 0.02, depthWrite: false})
    );
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set((west + east) / 2, 1.2, (north + south) / 2);
    mesh.renderOrder = 2;
    mesh.userData.flow = flow;
    return mesh;
  }

  async function update(target, distance, force = false) {
    /* close up, the app paints the live colours on its own roads; TomTom's flat picture is only shown from far away */
    group.visible = distance >= tilesFrom;
    if (!enabled || !key || document.hidden) return;
    const longitude = lon0 + target.x / metresEast;
    const latitude = lat0 - target.z / metresNorth;
    if (longitude < 54.9 || longitude > 55.7 || latitude < 24.8 || latitude > 25.5) {
      if (lastRequest) configure(key, true);
      status('Move the map to Dubai to see traffic.');
      return;
    }
    const zoom = Math.max(11, Math.min(15, Math.floor(Math.log2(36000000 / Math.max(1, distance)))));
    const size = 2 ** zoom;
    const x = Math.floor((longitude + 180) / 360 * size);
    const y = Math.floor((1 - Math.asinh(Math.tan(latitude * Math.PI / 180)) / Math.PI) / 2 * size);
    const request = `${zoom}/${x}/${y}`;
    if (!force && request === lastRequest && Date.now() < refreshAt) return;
    lastRequest = request;
    refreshAt = Date.now() + 120000;
    const current = ++generation;
    const signal = AbortSignal.timeout(15000);
    const tiles = [];
    for (let row = y - 1; row <= y + 1; row++) {
      for (let col = x - 1; col <= x + 1; col++) tiles.push(loadTile(zoom, col, row, signal));
    }
    const results = await Promise.allSettled(tiles);
    const meshes = results.filter(result => result.status === 'fulfilled').map(result => result.value);
    if (current !== generation) {
      meshes.forEach(dispose);
      return;
    }
    for (const mesh of [...group.children]) {
      group.remove(mesh);
      dispose(mesh);
    }
    for (const mesh of meshes) group.add(mesh);
    if (onFlow) onFlow(meshes.map(mesh => mesh.userData.flow).filter(Boolean));
    status(meshes.length === tiles.length ? 'Live road flow · TomTom'
      : meshes.length ? 'Some traffic tiles unavailable · TomTom'
      : 'Traffic unavailable · check your TomTom key or connection');
    return meshes.length === tiles.length && meshes.every(mesh => mesh.userData.flow);
  }

  return {configure, update};
}
