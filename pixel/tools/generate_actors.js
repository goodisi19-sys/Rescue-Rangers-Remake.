// Original thematic sprites and independent boss poses. Run: node pixel/tools/generate_actors.js
const fs=require("node:fs"),path=require("node:path");
const roster=[
  [
    [
      "mouse",
      "apron",
      "#aa8058",
      "#ead09c",
      "#a65336"
    ],
    [
      "beetle",
      "flour",
      "#94603b",
      "#e2bf80",
      "#d87d38"
    ],
    [
      "rat",
      "chef",
      "#977b70",
      "#ddc2a8",
      "#dd6746"
    ],
    [
      "moth",
      "flour",
      "#b99263",
      "#f3d9a1",
      "#b86239"
    ]
  ],
  [
    [
      "mouse",
      "vest",
      "#7c7662",
      "#c4ba96",
      "#a35347"
    ],
    [
      "spider",
      "barrel",
      "#806243",
      "#c29a6e",
      "#a86b40"
    ],
    [
      "rat",
      "bottle",
      "#827269",
      "#dac0a0",
      "#528365"
    ],
    [
      "bat",
      "cellar",
      "#735568",
      "#ae8797",
      "#c87d64"
    ]
  ],
  [
    [
      "cat",
      "scarf",
      "#767f92",
      "#c0c6d3",
      "#c36149"
    ],
    [
      "bird",
      "cap",
      "#788693",
      "#c5c6b6",
      "#b08250"
    ],
    [
      "beetle",
      "metal",
      "#656b85",
      "#a8b5c3",
      "#d29b62"
    ],
    [
      "bird",
      "wing",
      "#546779",
      "#97afbd",
      "#e6b66e"
    ]
  ],
  [
    [
      "crab",
      "rust",
      "#51777b",
      "#a2b9ae",
      "#ba8258"
    ],
    [
      "rat",
      "pipe",
      "#677d78",
      "#a5bba0",
      "#d0ad66"
    ],
    [
      "frog",
      "valve",
      "#6c8c65",
      "#b8ca86",
      "#b88b4e"
    ],
    [
      "bat",
      "drip",
      "#456575",
      "#8db4c4",
      "#e3b46e"
    ]
  ],
  [
    [
      "dog",
      "uniform",
      "#8c7865",
      "#d9c4a0",
      "#537f9c"
    ],
    [
      "mouse",
      "ticket",
      "#877c6d",
      "#cfbf9f",
      "#b14e48"
    ],
    [
      "robot",
      "signal",
      "#68818a",
      "#adc4c3",
      "#d8a43f"
    ],
    [
      "drone",
      "lamp",
      "#6e7c89",
      "#bec7c8",
      "#cf9754"
    ]
  ],
  [
    [
      "rat",
      "porter",
      "#92735c",
      "#dfc49a",
      "#ac584d"
    ],
    [
      "cat",
      "uniform",
      "#7e7180",
      "#c6b1b1",
      "#b9a14d"
    ],
    [
      "robot",
      "cargo",
      "#8d7256",
      "#d9b786",
      "#b3653e"
    ],
    [
      "drone",
      "wheel",
      "#8b776a",
      "#cfb594",
      "#bb794b"
    ]
  ],
  [
    [
      "dog",
      "scrap",
      "#927051",
      "#d2ac7a",
      "#b35d39"
    ],
    [
      "crab",
      "gear",
      "#7d8170",
      "#b5b69d",
      "#bd7942"
    ],
    [
      "robot",
      "weld",
      "#78695c",
      "#c1a68b",
      "#d68a4b"
    ],
    [
      "drone",
      "hook",
      "#70756c",
      "#b2b2a1",
      "#db9753"
    ]
  ],
  [
    [
      "robot",
      "belt",
      "#74858b",
      "#b9c9c6",
      "#d39b46"
    ],
    [
      "beetle",
      "gear",
      "#667681",
      "#adb8bd",
      "#c58242"
    ],
    [
      "crab",
      "weld",
      "#7a847f",
      "#c5c9b8",
      "#d09c4d"
    ],
    [
      "drone",
      "hook",
      "#637b82",
      "#abbebf",
      "#c58a41"
    ]
  ],
  [
    [
      "robot",
      "armor",
      "#527e8b",
      "#9fc9d0",
      "#c9ad46"
    ],
    [
      "frog",
      "coil",
      "#72988b",
      "#bddec0",
      "#caa14c"
    ],
    [
      "sentry",
      "laser",
      "#647b91",
      "#b4d7d9",
      "#e59c56"
    ],
    [
      "drone",
      "coil",
      "#668b92",
      "#aed3cc",
      "#e5b45c"
    ]
  ],
  [
    [
      "mouse",
      "clock",
      "#9b7955",
      "#e2c18f",
      "#b06c3d"
    ],
    [
      "spider",
      "gear",
      "#8d764d",
      "#d3b479",
      "#ab6140"
    ],
    [
      "sentry",
      "clock",
      "#8e7654",
      "#e1bd7c",
      "#ba703b"
    ],
    [
      "bird",
      "clock",
      "#80735a",
      "#c6af7f",
      "#ba7240"
    ]
  ],
  [
    [
      "cat",
      "aviator",
      "#9d715a",
      "#e7c5a0",
      "#6f9aad"
    ],
    [
      "dog",
      "goggles",
      "#9c745b",
      "#e2b88a",
      "#c38c46"
    ],
    [
      "robot",
      "prop",
      "#9c7764",
      "#cbbab1",
      "#d7a353"
    ],
    [
      "drone",
      "prop",
      "#817f89",
      "#c6c6d1",
      "#cc8750"
    ]
  ],
  [
    [
      "dog",
      "guard",
      "#836d6c",
      "#cfb4a1",
      "#b26146"
    ],
    [
      "crab",
      "steam",
      "#8d7563",
      "#c7ae8c",
      "#d39753"
    ],
    [
      "sentry",
      "armor",
      "#776d79",
      "#b9adb8",
      "#dc8a4c"
    ],
    [
      "drone",
      "steam",
      "#8c736c",
      "#d3b4a3",
      "#d09b4e"
    ]
  ]
];
function art(){
 const ink="#292633",shadow="#443540",white="#fff0cf";
 let parts=[];
 const R=(x,y,w,h,c)=>{if(w>0&&h>0)parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`)};
 const P=(points,c)=>parts.push(`<polygon points="${points.map(a=>a.join(",")).join(" ")}" fill="${c}"/>`);
 const shell=(pts,c)=>{
   P(pts,ink);
   const cx=pts.reduce((sum,p)=>sum+p[0],0)/pts.length;
   const cy=pts.reduce((sum,p)=>sum+p[1],0)/pts.length;
   const inset=pts.map(([x,y])=>[Math.round(cx+(x-cx)*.82),Math.round(cy+(y-cy)*.82)]);
   P(inset,c);
   const channels=c.slice(1).match(/../g).map(channel=>parseInt(channel,16));
   const tint=(offsets)=>"#"+channels.map((channel,i)=>
     Math.max(0,Math.min(255,channel+offsets[i])).toString(16).padStart(2,"0")).join("");
   const lit=tint([23,17,8]);
   const shade=tint([-24,-21,-8]);
   for(let i=0;i<inset.length;i++){
     const a=inset[i],b=inset[(i+1)%inset.length];
     if(Math.abs(b[0]-a[0])<4) continue;
     if(a[1]<cy-2&&b[1]<cy-2) P([a,b,[b[0],b[1]+1],[a[0],a[1]+1]],lit);
     if(a[1]>cy+2&&b[1]>cy+2) P([a,b,[b[0],b[1]-1],[a[0],a[1]-1]],shade);
   }
 };
 const rect=(x,y,w,h,c,hc)=>{R(x,y,w,h,ink);R(x+1,y+1,w-2,h-2,c);R(x+1,y+1,w-2,1,hc)};
 const disc=(x,y,r,c,h)=>{shell([[x-r,y-r+3],[x-r+3,y-r],[x+r-3,y-r],[x+r,y-r+3],[x+r,y+r-3],[x+r-3,y+r],[x-r+3,y+r],[x-r,y+r-3]],c);R(x-r+3,y-r+2,r,1,h)};
 function leg(x,y,step,c,h){shell([[x,y],[x+5,y],[x+5+step,y+5],[x+8+step,y+5],[x+8+step,y+8],[x+step,y+8],[x+step,y+6]],c);R(x+step+2,y+5,4,1,h)}
 function eye(x,y,warning){R(x,y,5,5,ink);R(x+1,y+1,3,3,warning?"#ffbd67":white);R(x+3,y+1,1,3,ink)}
 function bolt(x,y){R(x,y,3,3,ink);R(x+1,y+1,1,1,white)}
 function gear(x,y,rr,c,h){
   let a=[];for(let i=0;i<32;i++){let t=i*Math.PI/16,rad=i%4<2?rr:rr-2;a.push([Math.round(x+Math.cos(t)*rad),Math.round(y+Math.sin(t)*rad)])}shell(a,c);disc(x,y,Math.max(3,rr-4),shadow,h);R(x-1,y-1,3,3,h)
 }
 function accessory(name,body,hi,accent,phase){
   switch(name){
    case"apron":case"vest":case"uniform":case"porter":case"guard":R(11,15,9,10,ink);R(12,16,7,8,accent);R(13,17,5,1,hi);R(13,20,2,2,hi);break;
    case"chef":shell([[14,7],[14,3],[17,1],[20,1],[22,3],[25,3],[26,7],[24,9],[15,9]],hi);R(15,8,10,2,accent);break;
    case"cap":case"ticket":case"aviator":shell([[15,8],[15,4],[19,2],[24,3],[26,7],[29,7],[29,9],[15,9]],accent);R(18,4,6,1,hi);break;
    case"scarf":R(15,14,9,3,accent);P([[15,15],[8,15],[6,19],[15,18]],accent);R(10,16,3,1,hi);break;
    case"goggles":R(17,8,11,4,ink);R(18,9,4,2,hi);R(24,9,3,2,hi);break;
    case"flour":case"barrel":rect(5,12,9,10,accent,hi);R(7,15,5,2,hi);R(7,19,5,1,hi);break;
    case"bottle":rect(6,7,5,12,accent,hi);R(7,5,3,3,ink);R(7,12,3,2,hi);break;
    case"pipe":R(6,11,7,9,ink);R(7,12,4,6,accent);R(5,11,7,2,hi);break;
    case"valve":case"gear":case"clock":case"wheel":gear(12,16,5,accent,hi);break;
    case"signal":case"lamp":case"laser":case"coil":R(13,4,5,5,ink);R(14,5,3,3,phase===4?"#fbe17c":accent);R(15,5,1,1,white);break;
    case"cargo":rect(4,11,10,11,accent,hi);P([[5,12],[13,20],[13,21],[5,13]],hi);break;
    case"scrap":case"rust":case"metal":case"armor":rect(9,13,9,7,accent,hi);bolt(10,14);bolt(15,17);break;
    case"weld":rect(20,7,8,8,shadow,hi);R(22,9,4,2,accent);break;
    case"hook":R(14,21,3,5,ink);R(15,22,1,4,hi);P([[13,25],[13,28],[16,30],[20,28],[20,25],[18,25],[18,27],[16,27],[16,25]],accent);break;
    case"prop":case"steam":case"belt":rect(8,16,8,6,accent,hi);R(10,18,4,2,shadow);break;
    case"drip":case"cellar":case"wing":break;
    default:throw Error("unknown accessory "+name);
   }
 }
 function actor(spec,f){
   let [kind,acc,c,h,a]=spec,step=[-2,0,2,0,0,2][f],warn=f>=4;
   if(["mouse","rat","cat","dog"].includes(kind)){
    const tall=kind==="dog"||kind==="cat";
    // Tail behind the silhouette; different outlines and head shapes.
    if(kind==="rat")shell([[10,19],[5,18],[2,14],[1,11],[3,10],[4,14],[8,16],[12,16]],c);
    else if(kind==="cat")shell([[10,21],[5,19],[3,13],[4,7],[7,6],[9,9],[7,11],[7,15],[12,17]],c);
    else if(kind==="dog")shell([[9,18],[5,17],[2,13],[4,11],[8,14],[12,15]],c);
    else shell([[9,20],[4,19],[1,16],[2,14],[5,17],[10,17]],c);
    leg(9,23,-step,shadow,h);leg(18,23,step,c,h);
    shell([[8,15],[12,10],[20,10],[24,15],[24,24],[20,27],[10,26],[7,22]],c);R(11,15,6,7,h);R(10,24,10,1,shadow);
    if(kind==="mouse"){disc(13,8,5,c,h);disc(22,6,5,c,h);R(12,7,3,3,a);R(21,5,3,3,a)}
    else if(kind==="rat"){disc(14,8,4,c,h);P([[12,6],[15,6],[15,9],[12,9]],a)}
    else if(kind==="cat"){shell([[12,10],[12,1],[19,6],[24,6],[27,1],[28,11]],c);P([[14,4],[14,8],[17,7]],a);P([[25,5],[25,8],[27,7]],a)}
    else {shell([[12,5],[17,3],[18,9],[16,14],[12,14],[10,11]],shadow);R(12,6,3,5,c)}
    let jaw=warn&&f===5?2:0;
    shell([[15,7],[23,6],[27,9],[28,13],[31,14],[31,18+jaw],[28,20+jaw],[21,20],[15,16]],c);
    P([[21,14],[27,12],[30,14],[30,17],[27,19],[22,18]],h);R(29,13,3,3,ink);eye(21,9,warn);R(23,18,5,1,ink);
    let hand=f===5?4:f===4?2:step;
    shell([[20,16],[23,16],[25+hand,19],[29+hand,19],[29+hand,23],[24+hand,23],[20,20]],c);R(25+hand,19,3,2,h);
    accessory(acc,c,h,a,f);
   }else if(kind==="beetle"||kind==="spider"||kind==="crab"){
    const crab=kind==="crab",spider=kind==="spider";
    for(let i=0;i<3;i++){let x=6+i*7,y=22-(i%2);P([[x,y],[x-3+step*(i%2?1:-1),y+5],[x-1+step*(i%2?1:-1),y+8],[x+3,y+8],[x+1,y+4],[x+4,y]],ink);R(x+1,y+1,2,2,c)}
    if(spider){disc(10,17,8,c,h);disc(22,19,6,c,h);R(7,14,6,4,a);R(8,15,4,1,h)}
    else{shell([[4,13],[9,7],[20,7],[27,13],[28,23],[23,26],[8,26],[3,22]],c);P([[6,13],[11,9],[19,9],[22,13],[19,19],[7,19]],h);R(14,9,1,13,ink);R(8,15,3,2,a);R(18,15,3,2,a);disc(24,19,6,c,h)}
    eye(23,15,warn);
    if(crab){for(let j of [0,1]){let x=j===0?2:23,y=warn?7:13;shell([[x+2,20],[x+4,y+5],[x,y+3],[x,y],[x+3,y],[x+5,y+4],[x+7,y],[x+10,y],[x+10,y+5],[x+7,y+9],[x+5,23]],a);R(x+2,y+2,3,1,h)}}
    else{P([[23,14],[26,7-step],[27,7-step],[25,15]],ink);R(25,6-step,3,2,h)}
    accessory(acc,c,h,a,f);
   }else if(kind==="frog"){
    leg(6,23,-step,c,h);leg(19,23,step,c,h);
    shell([[6,19],[10,11],[19,10],[27,13],[30,21],[26,26],[9,26],[5,23]],c);P([[12,20],[26,18],[27,24],[12,25]],h);disc(16,10,5,c,h);disc(25,10,5,c,h);eye(23,8,warn);eye(14,8,warn);R(19,19,11,1,ink);
    if(f===5){R(27,18,5,2,a);R(28,18,4,1,h)}accessory(acc,c,h,a,f);
   }else if(kind==="bat"||kind==="moth"||kind==="bird"){
    const up=[-5,0,5,0,-3,4][f];
    if(kind==="bat"){shell([[14,15],[7,8+up],[1,5+up],[2,15+up],[6,19+up],[10,18+up],[13,23],[18,21]],c);shell([[18,16],[24,9+up],[31,5+up],[30,15+up],[26,19+up],[23,18+up],[20,23]],c);P([[5,10+up],[8,16+up],[13,18]],h);P([[28,10+up],[25,16+up],[20,18]],h)}
    else if(kind==="moth"){shell([[14,18],[8,4+up],[2,4+up],[1,13+up],[4,22+up],[10,24+up],[14,20]],c);shell([[18,18],[24,4+up],[30,4+up],[31,13+up],[28,22+up],[22,24+up],[18,20]],c);disc(6,13+up,3,h,a);disc(26,13+up,3,h,a)}
    else{shell([[13,18],[6,11+up],[1,11+up],[3,17+up],[8,20+up],[12,25],[17,24]],c);P([[4,14+up],[9,16+up],[14,22],[10,21]],h);P([[12,19],[3,25],[6,27],[17,23]],a)}
    shell([[11,13],[15,10],[21,10],[25,15],[24,22],[19,27],[14,26],[10,21]],c);R(14,17,6,6,h);
    if(kind==="bird"){shell([[19,10],[23,8],[27,11],[27,16],[23,18],[19,15]],c);P([[27,12],[31,14],[27,16]],a);eye(22,10,warn);leg(13,24,0,a,h);leg(19,24,step,a,h)}
    else{P([[13,11],[13,5],[17,10],[20,10],[24,5],[24,13]],c);eye(18,12,warn);R(16,19,5,2,ink);if(kind==="moth"){R(15,5,1,5,h);R(21,5,1,5,h)}}
    accessory(acc,c,h,a,f);
   }else if(kind==="robot"||kind==="sentry"){
    const turret=kind==="sentry";
    if(turret){rect(7,24,20,6,c,h);for(let x of [9,15,21]){disc(x,27,3,shadow,h);R(x-1+(f%4===2?2:0),26,1,2,h)}R(8+f%4*4,24,3,1,h)}
    else{leg(7,23,-step,c,h);leg(18,23,step,c,h)}
    shell([[7,13],[11,9],[23,9],[27,13],[26,23],[22,26],[10,26],[6,22]],c);R(10,13,12,7,shadow);R(11,14,9,1,h);bolt(9,21);bolt(23,21);
    rect(13,4,15,10,c,h);R(16,7,10,4,shadow);R(17,8,2,2,warn?"#ffd076":a);R(23,8,2,2,warn?"#ffd076":a);R(18,2,3,2,a);
    let gun=f===5?3:0;rect(22+gun,15,9,6,c,h);R(28+gun,17,3,2,ink);if(f===5)P([[30,14],[31,17],[30,21],[26,18]],"#ffce6d");
    accessory(acc,c,h,a,f);
   }else if(kind==="drone"){
    let blade=[14,7,10,5,12,8][f];R(15,3,2,6,ink);R(16-blade,3,blade*2,2,ink);R(17-blade,3,blade*2-2,1,h);R(7,10,18,13,ink);shell([[4,13],[9,8],[23,8],[28,13],[27,21],[22,24],[10,24],[5,21]],c);P([[8,13],[12,10],[22,10],[24,13],[20,16],[8,16]],h);R(18,13,9,6,ink);R(20,14,5,4,warn?"#ffd07a":a);R(10,22,3,5,shadow);R(22,22,3,5,shadow);if(f===5){R(21,24,4,3,"#f7ce77");R(22,27,2,3,a)}accessory(acc,c,h,a,f)
   }else throw Error("unknown body "+kind)
 }
 function enemyAtlas(){
  let groups=[];
  for(let stage=0;stage<roster.length;stage++)for(let k=0;k<4;k++)for(let f=0;f<6;f++){parts=[];actor(roster[stage][k],f);groups.push(`<g transform="translate(${(k*6+f)*36+2} ${stage*36+2})">${parts.join("")}</g>`)}
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1728" height="864" viewBox="0 0 864 432" shape-rendering="crispEdges">${groups.join("")}</svg>\n`;
 }
 // Bosses have independent body designs. Six poses: ready, wind-up, attack,
 // exposed recovery, impact, defeat. Draw at 64px logical with 2x atlas.
 function bossAtlas(){
  let groups=[];
  for(let k=0;k<4;k++)for(let f=0;f<6;f++){
   parts=[];
   let c=["#97714e","#806679","#658590","#ac754e"][k],h=["#e2be86","#d3a9ac","#b1d1d1","#edc08f"][k],a=["#b26b39","#b0584e","#d6a64a","#aa4942"][k],shift=f===2?3:f===4?-2:f===1?-3:0;
   if(f===5){
    shell([[4,48],[9,42],[21,39],[39,39],[52,44],[60,51],[58,59],[6,59]],c);R(10,52,43,4,h);R(18,54,9,2,ink);R(37,54,9,2,ink);P([[7,37],[13,28],[17,38],[12,42]],a);P([[49,37],[53,25],[57,38],[53,42]],a);
   } else if(k===0){
    // Mole: heavy digging gloves, wide snout, miner's helmet.
    shell([[10,37],[19,26],[39,26],[51,36],[55,52],[51,60],[11,60],[7,52]],c);
    P([[16,39],[27,33],[40,33],[46,45],[40,55],[19,55]],h);
    shell([[12,19],[16,11],[27,7],[43,11],[50,19],[49,31],[42,37],[23,37],[13,30]],c);
    shell([[10,17],[14,8],[23,3],[41,3],[50,10],[54,17],[53,20],[9,20]],a);R(13,16,37,2,h);rect(29,8,12,9,shadow,h);R(32,10,6,5,f===3?"#a4a69a":"#f7db87");
    shell([[26,24],[39,20],[51,25],[54,30],[49,35],[35,35],[26,31]],h);R(46,24,8,5,ink);eye(34,20,f===1||f===2);R(34,32,12,2,ink);R(39,33,3,2,white);
    for(let j=0;j<2;j++){let x=j===0?2:45,y=f===1?22:f===2?33:f===3?43:39;shell([[x,y+7],[x+5,y],[x+12,y],[x+17,y+6],[x+17,y+15],[x+11,y+20],[x+3,y+17]],a);R(x+3,y+6,10,3,h);for(let q=0;q<3;q++)R(x+3+q*4,y+15,2,4,white)}
    R(12,57,15,4,ink);R(38,57,15,4,ink)
   }else if(k===1){
    // Mepps: lanky pointed-eared cat, long jacket, nimble attack.
    shell([[14,35],[7,36],[4,27],[1,24],[2,20],[6,20],[11,29],[18,30]],c);
    shell([[17,34],[25,29],[42,29],[48,40],[43,49],[41+shift,57],[49+shift,57],[49+shift,62],[34+shift,62],[31,48],[25,56],[29,60],[15,62],[12,57]],c);
    P([[22,34],[32,31],[40,33],[41,47],[23,47]],a);P([[27,32],[32,38],[38,32],[36,48],[30,48]],h);
    shell([[16,18],[14,3],[26,11],[37,10],[49,2],[50,19],[54,26],[50,33],[39,37],[23,32],[16,26]],c);P([[17,7],[18,16],[23,12]],a);P([[46,7],[44,15],[48,15]],a);P([[31,24],[42,19],[51,25],[48,32],[38,33]],h);R(48,22,5,4,ink);eye(37,17,f===1||f===2);R(39,30,10,1,ink);
    let y=f===1?18:f===2?30:37;shell([[40,35],[45,31],[50,y],[56,y-1],[62,y+2],[62,y+9],[54,y+10],[46,42],[40,43]],c);R(54,y+2,5,4,h);shell([[17,34],[10,39],[9,46],[15,48],[22,42]],c)
   }else if(k===2){
    // Robo-cat: armoured chassis, piston legs, ear antenna and gun.
    for(let x of [9,37]){rect(x,47,18,13,c,h);R(x+3,50,12,4,shadow);R(x+2,57,14,3,ink)}
    shell([[9,26],[15,19],[47,19],[55,28],[54,46],[46,52],[17,52],[8,45]],c);rect(17,29,30,17,shadow,h);R(20,32,24,4,a);for(let x of [22,30,38])R(x,39,4,3,h);bolt(12,29);bolt(49,44);
    shell([[17,5],[22,2],[28,10],[40,10],[48,2],[51,5],[52,23],[46,29],[22,29],[16,22]],c);R(23,14,24,9,ink);R(27,17,6,3,f===2?"#ffe37d":f===1?"#ff9861":a);R(38,17,6,3,f===2?"#ffe37d":f===1?"#ff9861":a);R(31,25,11,2,h);
    rect(1,28,12,18,c,h);rect(48+shift,28,15,14,c,h);R(54+shift,31,9,8,ink);R(55+shift,32,7,5,a);if(f===2)P([[61,29],[64,34],[61,40],[57,34]],"#ffdd7d")
   }else{
    // Fat Cat in a steam exosuit: wide tuxedo torso, pilot head, two piston gauntlets.
    shell([[6,34],[12,25],[23,21],[42,21],[54,28],[60,42],[56,56],[48,62],[15,62],[6,55]],c);P([[13,35],[25,26],[41,26],[53,35],[49,52],[17,52]],shadow);P([[25,27],[32,39],[40,27],[39,51],[25,51]],h);P([[25,30],[31,33],[37,30],[37,37],[31,34],[25,37]],a);
    shell([[19,12],[16,4],[27,8],[38,8],[48,3],[47,14],[51,19],[49,26],[40,30],[25,29],[17,24]],c);P([[28,20],[39,17],[47,20],[47,25],[38,28],[26,26]],h);R(42,18,5,4,ink);eye(33,13,f===1||f===2);R(34,25,8,1,ink);
    for(let x of [1,49]){let y=f===1?22:f===2?42:36;rect(x,y,14,17,c,h);R(x+2,y+3,10,3,a);R(x+3,y+8,8,2,shadow);R(x+2,y+13,10,2,h)}
    rect(10,55,18,7,shadow,h);rect(37,55,18,7,shadow,h);for(let x of [14,44]){R(x,31,4,12,ink);R(x+1,32,2,9,a)}
    if(f===2){P([[8,22],[4,13],[6,8],[11,12],[13,21]],"#a7b3b0");P([[53,22],[50,11],[55,5],[59,13],[57,22]],"#d2d7c5")}
   }
   if(f===3&&k>0){R(26,42,12,3,a);R(29,42,6,1,h)}
   if(f===4){P([[6,7],[9,1],[12,7],[17,9],[12,12],[9,17],[6,12],[1,9]],"#ffda89");R(9,6,1,7,white);R(6,9,7,1,white)}
   groups.push(`<g transform="translate(${f*68+2} ${k*68+2})">${parts.join("")}</g>`);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="816" height="544" viewBox="0 0 408 272" shape-rendering="crispEdges">${groups.join("")}</svg>\n`;
 }
 return [enemyAtlas(),bossAtlas()];
}
const [enemy,boss]=art();
const root=path.resolve(__dirname,"../art");
fs.writeFileSync(path.join(root,"enemy_deluxe.svg"),enemy);
fs.writeFileSync(path.join(root,"boss_deluxe.svg"),boss);
