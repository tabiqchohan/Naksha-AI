import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

class Viewer3DScreen extends StatefulWidget {
  final Map<String, dynamic> cbm;
  const Viewer3DScreen({super.key, required this.cbm});

  @override
  State<Viewer3DScreen> createState() => _Viewer3DScreenState();
}

class _Viewer3DScreenState extends State<Viewer3DScreen> {
  late final WebViewController _controller;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(NavigationDelegate(onPageFinished: (_) {
        _inject();
      }))
      ..loadHtmlString(_html());
  }

  void _inject() {
    final json = jsonEncode(widget.cbm);
    _controller.runJavaScript('window.renderCBM && window.renderCBM($json);');
    if (mounted) setState(() => _loading = false);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('3D Viewer'), actions: [IconButton(onPressed: _inject, icon: const Icon(Icons.refresh))]),
      body: Stack(children: [
        WebViewWidget(controller: _controller),
        if (_loading) const Center(child: CircularProgressIndicator()),
      ]),
    );
  }

  String _html() => r"""<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'/>
  <style>html,body{margin:0;height:100%;background:#0f172a;overflow:hidden}#info{position:absolute;left:12px;top:12px;color:#e2e8f0;font:12px sans-serif;background:rgba(15,23,42,.7);padding:8px 10px;border-radius:8px;z-index:2}</style>
  <script src='https://unpkg.com/three@0.160.0/build/three.min.js'></script></head>
  <body><div id='info'>Canonical CBM 3D preview (conceptual). Drag to orbit.</div>
  <script>
    const scene=new THREE.Scene(); scene.background=new THREE.Color(0x0f172a);
    const camera=new THREE.PerspectiveCamera(55,innerWidth/innerHeight,.1,5000); camera.position.set(30,30,30);
    const renderer=new THREE.WebGLRenderer({antialias:true}); renderer.setSize(innerWidth,innerHeight); document.body.appendChild(renderer.domElement);
    scene.add(new THREE.HemisphereLight(0xffffff,0x334155,1.1)); const dir=new THREE.DirectionalLight(0xffffff,.8); dir.position.set(20,40,20); scene.add(dir);
    const grid=new THREE.GridHelper(200,40,0x334155,0x1e293b); scene.add(grid);
    let root=new THREE.Group(); scene.add(root);
    let drag=false,px=0,py=0,theta=.8,phi=.9,r=45;
    renderer.domElement.addEventListener('pointerdown',e=>{drag=true;px=e.clientX;py=e.clientY;});
    addEventListener('pointerup',()=>drag=false);
    addEventListener('pointermove',e=>{if(!drag)return; theta-=(e.clientX-px)*0.005; phi=Math.max(.2,Math.min(1.4,phi-(e.clientY-py)*0.005)); px=e.clientX; py=e.clientY;});
    function clearRoot(){while(root.children.length){const o=root.children.pop(); o.traverse?.(n=>{n.geometry?.dispose?.(); if(Array.isArray(n.material)) n.material.forEach(m=>m.dispose?.()); else n.material?.dispose?.();});}}
    window.renderCBM=function(cbm){
      clearRoot();
      const levels=(cbm&&cbm.levels)||[];
      levels.forEach((lvl,li)=>{
        const z=(li)*((lvl.floor_to_floor_ft||11)*0.3048);
        (lvl.rooms||[]).forEach(rm=>{
          const g=rm.geometry||{}; const w=(g.width_ft||rm.width_ft||8)*0.3048; const d=(g.depth_ft||rm.depth_ft||8)*0.3048; const h=((g.height_ft)|| (lvl.floor_to_floor_ft||11))*0.3048;
          const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d), new THREE.MeshStandardMaterial({color:0x60a5fa,transparent:true,opacity:0.55}));
          mesh.position.set((g.x_ft||0)*0.3048 + w/2, z + h/2, (g.y_ft||0)*0.3048 + d/2);
          root.add(mesh);
          const edges=new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry), new THREE.LineBasicMaterial({color:0xbfdbfe}));
          edges.position.copy(mesh.position); root.add(edges);
        });
      });
    }
    function animate(){requestAnimationFrame(animate); camera.position.x=r*Math.sin(phi)*Math.cos(theta); camera.position.z=r*Math.sin(phi)*Math.sin(theta); camera.position.y=r*Math.cos(phi); camera.lookAt(0,5,0); renderer.render(scene,camera);} animate();
    addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth,innerHeight);});
  </script></body></html>""";
}
