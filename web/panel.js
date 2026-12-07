/* Mapa local, inventario de anclajes y movimientos del episodio. */
const ZoneView = (() => {
  const svgNS = 'http://www.w3.org/2000/svg';
  const byId = id => document.getElementById(id);
  const names = ['Fernando','Mario','Lara','Paula','Irene','Lucas','Ana','Diego','Clara','Mateo','Lucía','Hugo','Sofía','Álex','Elena','Nora'];
  let atlas, stations3d, pins, route, van, cargoLabel, onPick;
  let orderId, routeLength, snapshot, rackKey, feedRun, feedLength;
  const buttons = [];
  const riders = new Map();
  let riderLayer, selectedTrip, lastRun, currentStations;
  function svg(parent, name, attrs = {}, text = '') {
    const node = document.createElementNS(svgNS,name);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
    if (text) node.textContent = text;
    parent.append(node);
    return node;
  }
  function lines(points) {
    return 'M'+points.map(p=>p.join(',')).join('L');
  }
  function layer(parent,paths,attrs,close=false) {
    if (paths?.length) svg(parent,'path',{d:paths.map(p=>lines(p)+(close?'Z':'')).join(' '),...attrs});
  }
  async function init() {
    const [map,model] = await Promise.all(['/ferry-map.json','/station.gltf'].map(async url=>{
      const response=await fetch(url);
      if (!response.ok) throw Error(url);
      return response.json();
    }));
    atlas=map;
    stations3d=new Map(model.nodes.filter(n=>n.extras?.tag).map(n=>[n.extras.id,n]));
    const root=byId('map');
    root.setAttribute('viewBox', '0 45 '+map.width+' 640');
    const backdrop=svg(root,'g',{'aria-hidden':'true'});
    svg(backdrop,'rect',{x:0,y:0,width:map.width,height:map.height,fill:'#eae8dc'});
    for (const p of map.layers.coast) {
      layer(backdrop,[[...p,[2000,p.at(-1)[1]],[2000,p[0][1]]]],{fill:'#b7dce0'},true);
    }
    layer(backdrop,map.layers.green,{fill:'#bad4af'},true);
    layer(backdrop,map.layers.piers,{fill:'#dbd5c2',stroke:'#b9b8a7','stroke-width':1.4},true);
    layer(backdrop,map.layers.blocks,{fill:'#d7d4c7',stroke:'#cbcabc','stroke-width':.7},true);
    layer(backdrop,map.layers.roads,{fill:'none',stroke:'#c9c5b7','stroke-width':5.7});
    layer(backdrop,map.layers.roads,{fill:'none',stroke:'#fffdf3','stroke-width':4});
    for(const [name,[x,y,angle]] of Object.entries(map.labels)){
      svg(backdrop,'text',{transform:'translate('+x+','+y+') rotate('+angle+')','text-anchor':'middle',
        'font-size':9,fill:'#677061',stroke:'#fffdf3','stroke-width':2.3,'paint-order':'stroke'},name);
    }
    svg(backdrop,'text',{x:365,y:135,'font-size':13,fill:'#49757c'},'Bahía de San Francisco');
    route=svg(root,'path',{fill:'none',stroke:'#b64e18','stroke-width':4,'stroke-dasharray':'7 4','stroke-linecap':'round'});
    pins=svg(root,'g',{id:'station-pins'});
    van=svg(root,'g',{id:'van',visibility:'hidden','pointer-events':'none'});
    const icon=svg(van,'g',{transform:'translate(0,-20)'});
    svg(icon,'rect',{x:-15,y:-8,width:19,height:13,rx:2,fill:'#b34d18',stroke:'#fff','stroke-width':1.5});
    svg(icon,'path',{d:'M4,-6H11L16,0V5H4Z',fill:'#f7ab50',stroke:'#fff','stroke-width':1.3});
    svg(icon,'path',{d:'M6,-4H10L13,-1H6Z',fill:'#385963'});
    for(const cx of [-9,10]) svg(icon,'circle',{cx,cy:5,r:3.3,fill:'#223e34',stroke:'#fff'});
    cargoLabel=svg(icon,'text',{x:-6,y:2,'text-anchor':'middle','font-size':9,'font-weight':700,fill:'white'});
    svg(van,'circle',{r:2.5,fill:'#b34d18'});
    riderLayer=svg(root,'g',{id:'moving-bikes'});
    byId('show-rides').onchange=()=>{
      if(snapshot) updateRiders(snapshot.frame);
    };
    requestAnimationFrame(animate);
  }
  function makePins(stations) {
    stations.forEach((s,i)=>{
      const p=atlas.points[i];
      const group=svg(pins,'g',{role:'button',tabindex:0,'aria-label':s.name,'data-i':i,
        transform:'translate('+p.join(',')+')'});
      svg(group,'title',{},s.name);
      const circle=svg(group,'circle',{r:16,stroke:'white','stroke-width':3});
      const number=svg(group,'text',{'text-anchor':'middle',y:5,'font-weight':700,'font-size':15,fill:'white'});
      group.onclick=()=>onPick(i);
      group.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();onPick(i)}};
      buttons.push({group,circle,number});
    });
  }
  function updateRoute(frame, live) {
    const o=frame.order;
    const id=o?frame.version[0]+'/'+o.key:null;
    if (id!==orderId) {
      orderId=id;
      route.setAttribute('d',o?lines(atlas.routes[o.a+'-'+o.b]):'');
      van.setAttribute('visibility',o?'visible':'hidden');
      routeLength=o?route.getTotalLength():0;
    }
    snapshot={frame,live};
    if (o) cargoLabel.textContent=frame.cargo;
  }
  function animate() {
    if (snapshot) {
      const {frame,live}=snapshot;
      const order=frame.order;
      const age=frame.running&&live?Math.min(2,Math.max(0,(Date.now()-Date.parse(frame.sent))/1000)):0;
      const minute=frame.minute+Math.min(1,(frame.phase||0)+age/2);
      if(order) position(van,route,routeLength,minute,order.departure,order.arrival);
      for(const {marker,path,length,ride} of riders.values()){
        position(marker,path,length,minute,ride.start,ride.end);
      }
    }
    requestAnimationFrame(animate);
  }
  function position(marker,path,length,minute,start,end){
    const ratio=Math.max(0,Math.min(1,(minute-start)/(end-start)));
    const p=path.getPointAtLength(length*ratio);
    marker.setAttribute('transform','translate('+p.x+','+p.y+')');
  }
  function rideClock(offset){
    const minutes=18*60+offset;
    return Math.floor(minutes/60)+':'+String(minutes%60).padStart(2,'0');
  }
  function updateRiders(frame){
    const visible=byId('show-rides').checked;
    const active=visible?frame.cycling:[];
    if(lastRun!==frame.version[0]){
      selectedTrip=null;
      lastRun=frame.version[0];
    }
    for(const [id,item] of riders){
      if(!active.some(r=>r.trip===id)){
        item.marker.remove();riders.delete(id);
      }
    }
    if(!riders.has(selectedTrip)) selectedTrip=null;
    for(const ride of active){
      if(riders.has(ride.trip)) continue;
      const a=currentStations.findIndex(s=>s.id===ride.origin);
      const b=currentStations.findIndex(s=>s.id===ride.destination);
      const person=names[ride.bike%names.length];
      const title=person+' ha cogido la bici '+ride.bike+' a las '+rideClock(ride.start)+' en '+currentStations[a].name+'.';
      const points=b>=0?atlas.bike_routes[a+'-'+b]:atlas.external[a+'-'+ride.destination];
      // La geometría sirve para interpolar la posición. Nunca se añade al mapa.
      const path=document.createElementNS(svgNS,'path');
      path.setAttribute('d',lines(points));
      const marker=svg(riderLayer,'g',{role:'button',tabindex:0,'aria-label':title,'data-bike':ride.bike});
      svg(marker,'title',{},title);
      svg(marker,'circle',{r:13,fill:'#2554a1',stroke:'white','stroke-width':2});
      const symbol=svg(marker,'g',{color:'white','pointer-events':'none'});
      symbol.innerHTML=bike;
      const icon=symbol.firstChild;
      for(const [k,v] of Object.entries({x:-11,y:-9,width:22,height:18})) icon.setAttribute(k,v);
      const select=()=>{selectedTrip=ride.trip;updateRiders(snapshot.frame)};
      marker.onclick=select;
      marker.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select()}};
      riders.set(ride.trip,{marker,path,length:path.getTotalLength(),ride,title});
    }
    for(const [id,item] of riders) item.marker.setAttribute('aria-pressed',String(id===selectedTrip));
    const focus=riders.get(selectedTrip);
    const info=byId('ride-info');
    info.hidden=!visible;
    const text=focus?focus.title:active.length?'Pulsa una bici azul para ver quién la cogió.':
      'Sin bicicletas en circulación desde la última recogida.';
    if(info.textContent!==text)info.textContent=text;
  }
  const bike='<svg aria-hidden="true" viewBox="0 0 42 26" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="18" r="6"/><circle cx="33" cy="18" r="6"/><path d="M9 18l8-11 6 11H9m14 0 6-12 4 12M15 7h6m6-4h3l1 4"/></svg>';
  function rack(frame,s,i) {
    const key=[s.id,frame.stock[i],frame.caps[i]].join('/');
    if(key===rackKey)return;
    rackKey=key;
    const slotCount=stations3d.get(s.id).children.length;
    const scene=byId('scene');
    scene.replaceChildren();
    scene.setAttribute('aria-label',s.name+', '+frame.stock[i]+' bicicletas de '+frame.caps[i]+' plazas en servicio');
    for(let n=0;n<Math.max(slotCount,frame.caps[i]);n++) {
      const slot=document.createElement('span');
      const occupied=n<frame.stock[i], offline=n>=frame.caps[i];
      slot.className='dock'+(occupied?' occupied':offline?' off':'');
      slot.title='Plaza '+(n+1)+' · '+(occupied?'Bicicleta disponible':offline?'Fuera de servicio':'Libre');
      if(occupied)slot.innerHTML=bike;
      scene.append(slot);
    }
  }
  function feed(frame,stations) {
    const currentRun=frame.version[0];
    const log=byId('feed');
    if(feedRun!==currentRun) {
      log.replaceChildren();feedLength=0;feedRun=currentRun;
    }
    const events=frame.activity||[];
    for(let i=feedLength;i<events.length;i++) {
      const e=events[i], name=names[(e.bike ?? (i*7+e.station))%names.length];
      const station=stations[e.station].name;
      const qty=e.quantity+' bicicleta'+(e.quantity===1?'':'s');
      const vanEvent=e.kind==='load'||e.kind==='unload';
      const phrase=vanEvent?'La furgoneta ha '+(e.kind==='load'?'recogido ':'entregado ')+qty:
        name+' ha '+(e.kind==='pickup'?'cogido':'dejado')+(e.bike?' la bici '+e.bike:' una bicicleta');
      const li=document.createElement('li');
      if(vanEvent)li.className='delivery';
      li.dataset.kind=e.kind;
      const time=document.createElement('time');time.textContent=e.time;
      const msg=document.createElement('span');msg.textContent=(vanEvent?'🚐 ':'')+phrase+' en '+station+'.';
      li.append(time,msg);log.prepend(li);
    }
    feedLength=events.length;
    byId('feed-empty').hidden=events.length>0;
  }
  function draw(state,selected,pick) {
    const f=state.frame;
    onPick=pick;
    if(!buttons.length)makePins(state.stations);
    buttons.forEach(({group,circle,number},i)=>{
      circle.setAttribute('fill',[0,f.caps[i]].includes(f.stock[i])?'#ad4a25':'#236c55');
      circle.setAttribute('stroke',i===selected?'#18352a':'#fff');
      group.setAttribute('aria-pressed',String(i===selected));
      number.textContent=f.stock[i];
    });
    rack(f,state.stations[selected],selected);
    updateRoute(f,state.Q);
    currentStations=state.stations;
    updateRiders(f);
    feed(f,state.stations);
  }
  return {init,draw};
})();
