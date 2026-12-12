// Reproducible original room artwork, no commercial ROM/CHR assets.
// node pixel/tools/generate_deluxe_art.js
const fs=require("node:fs"),path=require("node:path");
const layouts={
  "1-1": [
    "window,9,29,100,100;sign,121,26,125,24;bread,120,59,126,126;counter,4,162,94,34",
    "rack,8,31,76,108;oven,93,33,81,120;tools,184,39,65,112;counter,16,151,226,47",
    "sack,9,76,85,118;sack,100,98,56,94;bread,158,30,91,105;sign,112,25,40,44",
    "oven,7,43,112,139;oven,137,43,112,139;pipe,24,16,208,19",
    "bread,7,26,80,155;bread,93,21,76,166;bread,175,38,76,148",
    "mixer,10,49,94,144;mixer,144,49,94,144;tools,111,25,35,111;counter,8,183,240,15",
    "vent,21,35,84,88;vent,148,35,84,88;pipe,7,19,242,18;pipev,119,38,18,151",
    "trolley,10,103,112,89;bread,128,27,118,111;trolley,143,145,105,53",
    "arch,6,28,126,171;stairs,146,40,100,158;sign,25,44,43,46",
    "bread,8,27,114,151;rack,134,25,110,162;sack,109,134,40,56"
  ],
  "2-1": [
    "city,0,49,256,158;ladder,8,27,76,174;dormer,107,68,124,104;antenna,194,10,44,65",
    "city,0,55,256,152;chimney,14,54,46,149;tank,93,34,132,165;antenna,213,14,33,77",
    "city,0,58,256,147;chimney,12,53,60,149;pipev,87,35,27,165;dormer,133,77,114,118",
    "city,0,43,256,165;dormer,3,69,117,127;chimney,154,25,65,177;antenna,224,14,27,76",
    "city,0,67,256,142;dormer,38,32,177,167;antenna,205,15,44,62",
    "city,0,60,256,149;chimney,7,59,52,141;vent,112,78,97,96;ladder,215,36,37,158",
    "city,0,53,256,155;vent,14,54,106,108;pipev,137,32,26,166;vent,173,81,76,81",
    "city,0,64,256,144;tank,9,37,117,162;dormer,139,73,109,118;antenna,216,15,31,68",
    "city,0,41,256,167;chimney,5,75,52,125;sign,58,24,142,40;chimney,207,75,45,125",
    "city,0,59,256,149;ladder,13,30,90,172;hatch,166,135,80,61;pipev,132,42,24,160",
    "city,0,53,256,154;dormer,8,49,149,150;tank,173,61,73,138"
  ],
  "2-2": [
    "arch,8,25,119,176;gate,141,37,100,151;pipe,4,18,248,14;valve,105,75,46,46",
    "outlet,22,43,125,115;arch,148,28,104,171;pipev,2,23,17,173;lamp,185,34,24,45",
    "arch,8,28,120,174;arch,135,28,116,174;valve,109,52,42,42;pipe,0,16,256,14",
    "outlet,4,42,115,133;outlet,137,42,115,133;pipe,10,15,236,16;valve,111,92,34,34",
    "gate,12,33,102,156;arch,139,24,111,176;lamp,118,24,26,46;pipev,118,85,17,115",
    "outlet,10,58,103,106;outlet,145,58,103,106;valve,104,35,48,48;pipe,0,18,256,15",
    "arch,5,23,84,179;gate,96,23,64,169;arch,170,23,81,179;pipe,0,12,256,14",
    "outlet,6,45,125,132;gate,146,37,102,155;pipev,129,24,17,177",
    "arch,10,24,122,176;gate,149,27,95,170;ladder,106,39,37,155;valve,31,55,40,40",
    "arch,8,26,124,175;outlet,145,48,104,117;pipe,4,17,248,15"
  ],
  "3-1": [
    "stairs,8,23,108,178;map,139,31,105,53;bench,136,137,110,49;lamp,116,23,22,40",
    "booth,12,34,141,150;map,167,42,76,57;turnstile,158,131,86,59",
    "train,0,67,256,132;sign,61,19,134,25;lamp,13,24,20,42;lamp,222,24,20,42",
    "vent,13,42,105,105;pipe,3,17,250,20;pipev,132,35,26,164;panel,176,68,74,97",
    "map,25,35,112,70;bench,12,128,137,59;booth,166,53,84,133;lamp,135,19,24,43",
    "panel,13,40,112,153;motor,143,94,104,101;pipe,4,18,248,17",
    "train,0,38,256,161;sign,67,13,123,24",
    "train,0,48,256,151;gate,102,51,59,145;lamp,19,20,23,44",
    "booth,13,24,151,168;hatch,181,99,67,91;map,175,30,70,53"
  ],
  "3-2": [
    "window,17,37,101,82;window,140,37,101,82;gate,110,65,37,128;pipe,0,17,256,18",
    "rack,8,54,109,140;rack,138,33,109,160;pipe,0,14,256,19",
    "window,7,41,95,104;gate,105,25,48,169;window,162,41,87,104",
    "window,12,30,99,79;window,144,30,99,79;diner,8,114,112,78;diner,136,114,112,78",
    "bread,13,28,141,141;counter,8,174,240,21;window,170,40,75,74",
    "rack,9,38,91,159;motor,127,81,118,114;pipe,0,14,256,19",
    "gate,10,26,104,169;gate,140,26,104,169;panel,120,45,21,77",
    "cage,57,38,143,151;window,5,30,47,83;window,205,30,46,83",
    "window,6,35,83,94;window,166,35,83,94;gate,96,25,64,171;pipe,0,14,256,19",
    "window,14,41,94,95;gate,153,23,91,173;panel,117,61,25,80",
    "rack,8,31,114,159;rack,137,64,111,130;pipe,0,14,256,19"
  ],
  "4-1": [
    "city,0,60,256,147;crane,14,10,145,174;scrap,5,125,245,79",
    "scrap,0,77,122,130;scrap,131,53,125,154;gear,83,110,92,90",
    "crane,5,12,244,181;scrap,0,139,256,66",
    "scrap,7,94,98,111;motor,109,88,138,112;gear,8,41,58,59",
    "booth,19,36,144,160;gate,184,44,63,151;lamp,164,22,22,39",
    "crane,6,12,244,180;rack,18,117,85,87;rack,157,128,88,77",
    "gear,10,49,112,112;gear,125,77,116,116;scrap,0,165,256,41",
    "scrap,5,79,115,126;hatch,142,125,104,73;pipev,121,43,17,161",
    "factory,11,26,235,174;gate,102,66,73,132",
    "gear,9,47,126,126;scrap,142,56,112,146;rack,36,137,92,63"
  ],
  "4-2": [
    "pipe,0,18,256,20;panel,15,54,104,133;motor,141,73,107,124",
    "belt,6,98,244,94;motor,18,37,84,74;panel,157,35,86,73",
    "press,41,20,174,174;pipe,4,12,248,16",
    "press,6,28,113,166;press,137,24,113,170;pipe,0,10,256,16",
    "panel,9,33,110,159;tools,140,39,100,113;counter,134,158,115,34",
    "belt,5,108,246,89;motor,12,32,103,102;panel,153,37,91,88",
    "gear,13,37,106,106;gear,146,33,106,106;belt,8,156,240,43",
    "belt,4,51,248,54;belt,4,143,248,53;motor,92,80,75,65",
    "panel,12,28,152,157;gate,179,48,67,149;pipe,4,14,248,15",
    "motor,12,46,108,140;rack,144,32,101,159;pipe,0,15,256,18"
  ],
  "5-1": [
    "gate,13,35,97,161;panel,127,24,116,169;pipe,0,13,256,17",
    "coil,30,29,81,163;coil,144,29,81,163;panel,114,54,29,94",
    "capsule,15,26,103,167;panel,136,37,106,154",
    "coil,9,35,74,156;coil,174,35,74,156;capsule,96,31,63,161",
    "lab,11,30,137,161;panel,164,36,81,154;pipe,0,13,256,17",
    "coil,10,28,92,164;lab,125,37,118,154",
    "rack,12,45,111,146;panel,147,29,97,162",
    "capsule,71,22,114,172;coil,7,48,54,145;coil,195,48,54,145",
    "panel,15,32,143,163;gate,181,39,66,157;pipe,0,12,256,17",
    "lab,8,26,143,166;capsule,164,37,80,155"
  ],
  "5-2": [
    "gear,4,32,134,134;gear,129,75,112,112;pipe,0,12,256,21",
    "gear,13,38,112,112;gear,131,66,120,120;pendulum,106,19,45,159",
    "pendulum,52,18,76,177;gear,134,54,116,116;pipe,0,11,256,18",
    "gear,1,25,123,123;gear,116,71,127,127;gear,166,20,76,76",
    "clock,47,23,163,163;pipe,0,12,256,17",
    "pendulum,16,18,91,178;pendulum,147,18,91,178;gear,101,92,55,55",
    "gear,5,20,113,113;gear,133,25,118,118;gear,86,110,88,88",
    "clock,37,15,182,182;pipe,0,8,256,14",
    "city,0,57,256,150;arch,12,19,111,182;crane,126,14,126,174",
    "clock,10,20,142,142;gear,158,58,94,94;pipe,0,12,256,16"
  ],
  "6-1": [
    "cloud,0,24,256,181;hull,7,47,249,150;port,54,75,74,74;port,169,75,74,74",
    "cloud,0,34,256,171;hull,45,35,211,162;pipe,4,158,248,18",
    "cloud,0,25,256,180;hull,3,39,242,155;pipev,107,25,24,171;propeller,169,54,77,77",
    "cloud,0,28,256,177;hull,0,36,256,161;port,20,56,75,75;port,156,71,81,81",
    "cloud,0,34,256,172;hull,4,30,248,165;pipe,8,36,240,24;pipev,130,60,24,135;port,26,86,76,76",
    "cloud,0,23,256,182;hull,60,47,196,148;pipe,0,143,256,24;propeller,158,64,85,85",
    "cloud,0,24,256,180;hull,0,33,256,161;port,17,55,73,73;port,151,53,87,87;pipe,0,26,256,16",
    "cloud,0,29,256,177;hull,17,36,239,160;stairs,144,49,105,148;port,38,60,86,86",
    "cloud,0,23,256,182;hull,4,27,248,170;hatch,145,82,96,111;port,24,64,86,86",
    "cloud,0,29,256,176;hull,4,30,248,164;port,71,36,119,119;pipe,4,165,248,17"
  ],
  "6-2": [
    "hatch,20,44,102,150;pipev,133,24,23,175;panel,165,48,81,142;pipe,0,15,256,18",
    "pipe,0,18,256,20;pipev,30,28,28,172;pipev,188,28,28,172;valve,77,75,94,94",
    "belt,7,111,242,86;motor,15,39,103,86;panel,151,38,93,87",
    "coil,15,30,94,165;coil,146,30,94,165;pipe,0,12,256,17",
    "motor,30,24,196,172;pipe,0,12,256,17",
    "stairs,6,39,111,158;port,141,36,101,101;panel,140,143,103,50",
    "port,12,32,112,112;panel,145,37,103,157;pipe,0,15,256,17",
    "motor,52,25,153,171;pipev,11,30,22,168;pipev,224,30,22,168",
    "motor,29,22,198,174;valve,3,46,38,38;valve,214,46,38,38",
    "clock,76,22,104,104;panel,12,141,233,53;port,5,34,63,63;port,188,34,63,63",
    "rack,6,57,112,139;motor,133,32,116,163;pipe,0,12,256,17"
  ]
};
const palettes={
  '1-1': ['#c9844a','#a45a39','#462a3d','#794333','#e8a65a','#f8ca80','#fff0bb','#99502e','#f2a94f','#a9775d','#27304d','plaster'],
  '2-1': ['#5963a0','#3d4379','#181d42','#2c315e','#7480b7','#b8c5e0','#f7dfb0','#9c4c56','#e5a56b','#8794ae','#141e49','sky'],
  '2-2': ['#327c74','#28645f','#103b47','#225966','#46a99b','#8ad3bb','#d8f6c4','#9d6448','#d4a074','#679e91','#102f41','brick'],
  '3-1': ['#829ca2','#607c8b','#1b304a','#385c70','#b5c6b5','#e7e5c4','#fff0b2','#477f8d','#d5aa62','#78acaa','#203b55','tile'],
  '3-2': ['#a46767','#783f58','#31283e','#533343','#c88964','#f0c995','#fff1c1','#754039','#d8a76a','#678b78','#283a4b','panel'],
  '4-1': ['#bd6843','#8e493b','#25384a','#60404b','#dd8650','#f2b66f','#ffe1a0','#a85236','#e9a160','#718b94','#263e55','sky'],
  '4-2': ['#597f9a','#3e607b','#162e4e','#294760','#84acc0','#d3c8a4','#ffe29a','#416d87','#f3ac4f','#9daab0','#19364e','panel'],
  '5-1': ['#6973a4','#494b87','#1e2758','#334378','#5cafd1','#a6e2d9','#e8ffca','#417a90','#7fe5dd','#778bb0','#1b2b58','panel'],
  '5-2': ['#b68748','#8d5d3c','#29253f','#5b3b4e','#d1a459','#f3d28a','#fff0b3','#9e6740','#e8b060','#8b8290','#252344','brick'],
  '6-1': ['#b56b58','#864956','#293655','#524057','#df956b','#f4be87','#fff0bb','#aa6651','#e9ab6a','#829dc2','#365986','sky'],
  '6-2': ['#9c5360','#71394d','#281f3e','#512d44','#ca705d','#f7aa6b','#ffe3a1','#9a4c41','#f3b35e','#7c8798','#293054','panel'],
};
function render(level,scenes,pal){
 const [base,alt,deep,dark,mid,hi,edge,floor,trim,metal,sky,style]=pal;
 let ox=0,oy=0,sx=1,sy=1,parts=[],rooms=[];
 const clamp=(n,m)=>Math.max(0,Math.min(m,Math.round(n*2)/2));
 function R(x,y,w,h,c){let a=clamp(ox+x*sx,256),b=clamp(oy+y*sy,240),z=clamp(ox+(x+w)*sx,256),t=clamp(oy+(y+h)*sy,240);if(z>a&&t>b)parts.push(`<path fill="${c}" d="M${a} ${b}h${z-a}v${t-b}h${a-z}z"/>`)}
 function P(pts,c){parts.push(`<polygon fill="${c}" points="${pts.map(([x,y])=>clamp(ox+x*sx,256)+","+clamp(oy+y*sy,240)).join(" ")}"/>`)}
 function E(x,y,rx,ry,c){let pts=[];for(let i=0;i<16;i++){let a=i*Math.PI/8;pts.push([x+Math.cos(a)*rx,y+Math.sin(a)*ry])}P(pts,c)}
 function B(x,y,w,h,c=mid){
   const bevel=Math.min(4,w/7,h/7);
   P([[x+bevel,y],[x+w-bevel,y],[x+w,y+bevel],[x+w,y+h-bevel],
      [x+w-bevel,y+h],[x+bevel,y+h],[x,y+h-bevel],[x,y+bevel]],deep);
   P([[x+bevel+1,y+1],[x+w-bevel-1,y+1],[x+w-1,y+bevel],
      [x+w-1,y+h-bevel],[x+w-bevel,y+h-1],[x+bevel,y+h-1],
      [x+1,y+h-bevel],[x+1,y+bevel]],c);
   P([[x+1,y+bevel],[x+bevel+1,y+1],[x+w-bevel-1,y+1],
      [x+w-bevel-3,y+3],[x+bevel+1,y+3],[x+1,y+bevel+3]],hi);
   P([[x+w-1,y+bevel],[x+w-1,y+h-bevel],[x+w-bevel,y+h-1],
      [x+bevel,y+h-1],[x+bevel+3,y+h-3],[x+w-bevel-2,y+h-3]],dark);
 }
 function bolt(x,y){R(x,y,2,2,dark);R(x,y,1,1,hi)}
 function pipe(v){if(v){R(24,0,52,100,deep);R(28,0,44,100,metal);R(34,0,8,100,hi);R(60,0,12,100,dark);for(let y of [5,48,88])B(15,y,70,8,metal)}else{R(0,24,100,52,deep);R(0,28,100,44,metal);R(0,34,100,8,hi);R(0,60,100,12,dark);for(let x of [3,47,88])B(x,15,8,70,metal)}}
 function wheel(clock=false,rad=46){let pts=[];if(!clock){for(let i=0;i<48;i++){let a=i*Math.PI/24,rr=i%4<2?rad:rad*.83;pts.push([50+Math.cos(a)*rr,50+Math.sin(a)*rr])}P(pts,deep);P(pts.map(([x,y])=>[50+(x-50)*.93,50+(y-50)*.93]),mid)}E(50,50,rad*.86,rad*.86,dark);E(50,50,rad*.78,rad*.78,hi);E(50,50,rad*.68,rad*.68,clock?"#c3ac80":deep);
 if(clock){for(let i=0;i<12;i++){let a=i*Math.PI/6;R(48+Math.sin(a)*rad*.55,48-Math.cos(a)*rad*.55,3,4,dark)}P([[48,53],[51,50-rad*.47],[54,53]],deep);P([[47,48],[50+rad*.37,50+rad*.16],[48,53]],dark)}else for(let i=0;i<6;i++){let a=i*Math.PI/3,dx=Math.cos(a),dy=Math.sin(a),u=-dy*4,v=dx*4;P([[50+u,50+v],[50+dx*rad*.70+u,50+dy*rad*.70+v],[50+dx*rad*.70-u,50+dy*rad*.70-v],[50-u,50-v]],mid)}
 E(50,50,rad*.23,rad*.23,deep);E(50,50,rad*.17,rad*.17,hi);E(50,50,rad*.08,rad*.08,dark)}
 function arch(grate){let a=[[2,100],[2,34],[7,20],[17,9],[34,2],[66,2],[83,9],[93,20],[98,34],[98,100]];P(a,deep);P(a.map(([x,y])=>[50+(x-50)*.96,2+y*.98]),mid);P([[12,100],[12,37],[17,23],[27,14],[39,11],[61,11],[73,14],[83,23],[88,37],[88,100]],deep);R(14,48,72,52,dark);for(let y=53;y<100;y+=11){R(14,y,72,1,deep);for(let x=17+(y%2)*8;x<84;x+=24)R(x,y,1,10,deep)}for(let y=41;y<100;y+=12){R(3,y,9,1.5,dark);R(88,y,9,1.5,dark);R(3,y+1.5,2,8,hi)}for(let x of [15,30,49,69,84]){let y=x<25||x>75?14:x<40||x>60?6:1;P([[x-1,y],[x+1,y],[x+3,y+8],[x+1,y+8]],dark)}if(grate){for(let x=19;x<85;x+=11){R(x,37,4,63,deep);R(x,38,1.5,61,metal)}R(16,54,69,3,metal);R(16,81,69,3,metal)}}
 function window(port){if(port){E(50,50,48,48,deep);E(50,50,44,44,mid);E(50,50,36,36,hi);E(50,50,32,32,sky);for(let i=0;i<8;i++){let a=i*Math.PI/4;bolt(49+Math.cos(a)*40,49+Math.sin(a)*40)}P([[24,42],[40,20],[46,20],[29,46]],metal);R(48,22,3,56,dark)}else{B(0,0,100,100,dark);B(5,6,90,87,sky);for(let i=0;i<7;i++){let x=7+i*13,y=57+(i*17)%24;R(x,y,12,93-y,deep);R(x+2,y+6,3,3,metal)}P([[9,10],[25,10],[9,36]],metal);P([[78,10],[86,10],[49,63],[43,63]],metal);R(48,7,4,86,mid);R(7,48,86,3,mid);R(1,94,98,4,dark)}}
 function panel(){B(0,0,100,100,metal);B(8,8,84,34,deep);R(14,13,72,24,"#354e51");for(let x=15;x<80;x+=12)R(x,17,7,13,x%3===0?"#9bbb97":"#6c9e8d");R(11,47,78,3,dark);for(let y of [55,70,85])for(let x of [15,35,55,75]){E(x,y,5,5,deep);E(x,y-1,3,3,(x+y)%3===0?"#c68b51":hi)}for(let x of [4,94])for(let y of [4,94])bolt(x,y)}
 function cabinet(bread){B(0,0,100,100,mid);R(6,7,88,85,deep);for(let y=11;y<90;y+=27){for(let x=10;x<87;x+=18){if(bread){stamp(loaf,{"+":"#e8c389",a:"#d7a15b",b:"#9b5b39",H:"#ffe0a2"},x-1,y+3+(x%3),2,2);}else{B(x,y,14,19,alt);R(x+4,y+5,6,3,hi);R(x+3,y+13,8,1,deep)}}R(5,y+21,90,3,mid);R(5,y+21,90,1.3,hi)}R(4,4,4,91,hi);R(92,4,3,91,dark)}
 function city(){for(let i=0;i<9;i++){let x=i*12-3,y=24+(i*19)%39,w=10+(i%3)*3;R(x,y,w,100-y,dark);R(x,y,w,2,mid);for(let yy=y+5;yy<95;yy+=9)for(let xx=x+2;xx<x+w-2;xx+=5)R(xx,yy,2,3,(i+yy)%4===0?hi:alt)}for(let i=0;i<6;i++){let x=i*19-3,y=48+(i*23)%32;R(x,y,17,100-y,deep);R(x,y,17,1.2,dark);for(let yy=y+4;yy<98;yy+=10)R(x+5,yy,2,4,mid)}}
 // Hand drawn pixel clusters. Dots leave the underlying material visible.
 function stamp(rows,colors,x,y,w,h){
   for(let row=0;row<rows.length;row++){
     for(let col=0;col<rows[row].length;col++){
       const color=colors[rows[row][col]];
       if(color) R(x+col*w,y+row*h,w,h,color);
     }
   }
 }
 const loaf=["....++...","..++aa+..",".+aHaa+a.","+aaaaHaa+","aaaaaaaab","aabbbbbbb",".bbbbbbb."];
 const rust=["...a....","..aaa...","...aab..",".aaabb..","..bbb.b.","....b..."];
 const reflection=["...hh...","..hh....",".hh..h..","hh..h...","...h...."];
 function masonryLedge(x,y,left,right){
   R(x,y,16,6,deep);
   R(x,y,16,1,edge);
   R(x,y+1,16,3,trim);
   R(x+2,y+2,5,1,edge);
   R(x+9,y+3,4,1,floor);
   if(left) stamp(["aaa..","abb..","ab...","a...."],{a:dark,b:floor},x+1,y+5,1.5,1.5);
   if(right) stamp(["..aaa","..bba","...ba","....a"],{a:dark,b:floor},x+7,y+5,1.5,1.5);
 }
 function platform(x,y,left,right){
   masonryLedge(x,y,left,right);
   if(["1-1","3-2"].includes(level.stage)){
     R(x+1,y+3,14,1,floor);
     R(x+3,y+3,3,1,hi);
     if(left||right) R(x+(left?2:12),y+5,2,6,floor);
   }else if(["4-2","5-1","6-1","6-2"].includes(level.stage)){
     R(x+1,y+3,14,2,metal);
     bolt(x+2,y+3);bolt(x+12,y+3);
     if(left||right) R(x+(left?2:12),y+6,3,5,metal);
   }
 }
 function prop(name){
 switch(name){
 case"window":window(false);
   stamp(reflection,{h:hi},11,13,3,3);
   if(level.stage==="2-1"){
     P([[0,28],[46,0],[54,0],[100,28],[96,34],[50,8],[4,34]],deep);
     P([[5,27],[48,2],[93,27],[88,28],[49,8],[9,30]],trim);
   }
   break;case"port":window(true);break;case"arch":arch(false);break;case"gate":arch(true);break;
 case"pipe":pipe(false);break;case"pipev":pipe(true);break;case"valve":pipe(true);wheel(false,36);break;
 case"rack":cabinet(false);break;case"bread":cabinet(true);break;case"panel":panel();break;
 case"gear":wheel();
   for(let i=0;i<6;i++){
     const a=i*Math.PI/3;
     bolt(49+Math.cos(a)*25,49+Math.sin(a)*25);
   }
   break;case"clock":wheel(true);break;case"city":city();break;
 case"sign":B(0,0,100,100,dark);R(6,11,88,78,alt);{const glyphs=level.stage==="1-1"?["111101110101111","010101111101101","101110100110101","111100110100111","110101110101101","101101010010010"]:level.stage==="3-1"?["111100111001111","111010010010010","010101111101101","111010010010010","111010010010111","101111111111101"]:["101111111111101","111100110100111","111010010010010","110101110101101","111101101101111"];let step=86/glyphs.length;for(let i=0;i<glyphs.length;i++)for(let y=0;y<5;y++)for(let x=0;x<3;x++)if(glyphs[i][y*3+x]==="1")R(8+i*step+x*step*.25,20+y*12,step*.24,10,hi)}break;
 case"lamp":R(46,0,8,28,deep);P([[26,25],[74,25],[93,61],[7,61]],dark);P([[31,27],[69,27],[82,56],[18,56]],mid);R(25,60,50,11,hi);R(35,62,30,7,edge);P([[25,72],[75,72],[100,100],[0,100]],alt);break;
 case"oven":B(0,0,100,100,mid);R(7,7,86,10,dark);for(let x=12;x<90;x+=22){E(x,12,4,4,deep);E(x,11,2,2,hi)}B(6,24,88,48,"#633f37");R(13,31,74,35,"#452c2d");P([[15,65],[21,47],[36,55],[46,40],[60,54],[70,48],[84,65]],"#aa583a");R(15,63,69,3,"#d48c4c");R(33,76,34,4,deep);R(36,76,29,1.5,hi);B(7,85,86,10,dark);
   for(const [x,y] of [[5,26],[86,18],[10,75]]) stamp(rust,{a:floor,b:dark},x,y,1.5,1.5);
   for(let x=14;x<86;x+=12) R(x,68,6,1,trim);
   break;
 case"sack":for(let [x,y,w,h] of [[4,34,39,65],[52,28,43,71],[29,2,43,66]]){P([[x+10,y],[x+w-10,y],[x+w-14,y+11],[x+w-2,y+22],[x+w,y+h-11],[x+w-7,y+h],[x+6,y+h],[x,y+h-11],[x+2,y+22],[x+14,y+11]],deep);P([[x+11,y+2],[x+w-11,y+2],[x+w-15,y+12],[x+w-4,y+24],[x+w-3,y+h-10],[x+w-8,y+h-3],[x+8,y+h-3],[x+3,y+h-10],[x+4,y+24],[x+15,y+12]],"#b79468");R(x+9,y+12,w-18,3,"#6e5542");P([[x+7,y+30],[x+12,y+25],[x+11,y+h-12],[x+7,y+h-16]],"#dac093");R(x+17,y+40,w-30,15,"#866547")}break;
 case"counter":case"trolley":B(1,4,98,85,mid);B(6,13,88,52,alt);for(let x of [9,74]){R(x,67,16,28,dark);E(x+8,92,8,8,deep);E(x+8,92,3,3,hi)}R(0,0,100,8,hi);break;
 case"mixer":B(66,9,27,83,metal);P([[12,7],[79,7],[94,20],[94,34],[8,34],[8,16]],mid);R(13,13,62,3,hi);R(45,34,6,25,dark);P([[12,65],[74,65],[65,92],[24,92]],deep);P([[16,67],[70,67],[62,89],[27,89]],metal);R(20,68,44,4,hi);R(42,53,10,11,hi);break;
 case"tools":B(0,0,100,12,mid);for(let x of [16,39,64,87]){R(x-1,10,3,42+(x%3)*8,dark);E(x,58+(x%3)*8,8,14,metal);E(x,58+(x%3)*8,4,8,dark);R(x-2,18,2,27,hi)}break;
 case"vent":B(0,0,100,100,metal);E(50,50,43,43,deep);E(50,50,38,38,dark);for(let y=18;y<85;y+=11){R(16,y,68,4,mid);R(16,y,68,1,hi)}E(50,50,6,6,metal);break;
 case"ladder":for(let x of [15,76]){R(x,0,6,100,dark);R(x,0,2,100,metal)}for(let y=8;y<100;y+=12){R(18,y,60,3,metal);R(18,y,60,1,hi);P([[18,y+4],[78,y+4],[18,y+15],[18,y+13]],dark)}break;
 case"chimney":B(17,10,66,90,alt);B(8,2,84,13,mid);for(let y=22;y<100;y+=11){R(19,y,62,1,dark);R(33+(y%2)*22,y,1,10,dark)}break;
 case"dormer":B(13,38,74,62,alt);P([[0,40],[50,3],[100,40],[92,47],[50,14],[8,47]],deep);P([[2,39],[50,6],[98,39],[92,41],[50,13],[8,41]],mid);B(32,43,36,48,sky);R(49,45,3,43,mid);R(34,64,32,2,mid);R(36,47,10,13,hi);break;
 case"antenna":R(47,4,4,96,metal);R(48,4,1,96,hi);for(let [y,w] of [[10,90],[28,71],[45,48]]){R(50-w/2,y,w,2,metal);R(50-w/2,y-2,2,6,mid);R(50+w/2-2,y-2,2,6,mid)}P([[15,100],[50,69],[85,100],[80,100],[50,77],[20,100]],dark);break;
 case"tank":E(50,12,44,12,deep);B(7,12,86,59,alt);E(50,65,43,10,dark);E(50,10,41,9,mid);for(let x=12;x<92;x+=10)R(x,20,1,42,dark);for(let x of [13,80])R(x,70,7,30,metal);P([[20,74],[82,94],[82,98],[20,78]],metal);P([[80,74],[18,94],[18,98],[80,78]],metal);break;
 case"hatch":B(0,0,100,100,metal);B(9,8,82,84,dark);R(13,13,74,73,alt);for(let y=22;y<82;y+=16)R(16,y,68,2,dark);E(50,50,20,20,deep);E(50,50,15,15,mid);R(48,34,4,32,hi);R(34,48,32,4,hi);for(let x of [5,93])for(let y of [5,93])bolt(x,y);break;
 case"outlet":E(50,50,49,49,deep);E(50,50,45,45,metal);E(50,50,36,36,hi);E(50,50,32,32,deep);for(let i=0;i<8;i++){let a=i*Math.PI/4;bolt(49+Math.cos(a)*40,49+Math.sin(a)*40)}R(23,66,54,5,dark);R(25,67,50,1,mid);break;
 case"stairs":for(let i=0;i<7;i++){let x=i*10,y=84-i*11;B(x,y,100-x,16,alt);R(x+2,y+2,98-x,1,hi)}P([[0,70],[85,0],[89,0],[3,74]],metal);for(let i=0;i<6;i++)R(i*15,69-i*12,2,16,metal);break;
 case"map":B(0,0,100,100,dark);R(5,8,90,83,"#b2a893");for(let i=0;i<4;i++){let y=20+i*18,c=["#8e5c4c","#5b7a79","#9f8c56","#5c6e8d"][i];R(13,y,74,3,c);R(32+i*9,y,3,65-y+i*3,c);for(let x of [18,42,65,84])E(x,y+1.5,2.4,2.4,deep)}break;
 case"bench":B(7,6,86,48,alt);for(let y=15;y<45;y+=11)R(11,y,78,2,dark);B(1,56,98,15,mid);R(9,71,8,29,dark);R(83,71,8,29,dark);break;
 case"booth":B(0,0,100,100,mid);B(8,12,84,48,sky);R(49,14,3,44,metal);R(9,45,82,3,metal);B(7,64,86,29,alt);R(20,70,30,8,dark);break;
 case"turnstile":for(let x of [5,58]){B(x,17,34,83,metal);R(x+5,22,23,6,dark);R(x+13,37,13,5,hi);P([[x+23,37],[x+48,25],[x+48,29],[x+23,41]],metal);P([[x+23,41],[x+48,55],[x+48,59],[x+23,45]],metal)}break;
 case"train":B(0,0,100,100,metal);R(0,66,100,8,trim);for(let x of [4,27,52,75]){B(x,13,20,42,sky);R(x+3,17,1,30,mid)}R(48,8,3,84,deep);R(0,84,100,8,dark);for(let x of [13,81]){
     E(x,94,10,7,deep);E(x,94,6,4,dark);R(x-2,93,4,2,metal);
   }
   for(let x of [8,31,56,79]) stamp(reflection,{h:metal},x,21,1.4,2.4);
   R(8,77,32,1,hi);R(58,77,27,1,hi);
   break;
 case"diner":B(4,23,90,27,alt);B(0,49,100,10,mid);R(44,59,10,41,dark);for(let x of [5,73]){B(x,69,22,10,alt);R(x+7,79,7,21,dark)}E(50,41,12,6,hi);E(50,40,7,3,alt);break;
 case"cage":B(0,0,100,100,deep);R(7,6,86,86,deep);for(let x=9;x<95;x+=10){R(x,6,3,89,metal);R(x,6,1,89,hi)}R(4,31,92,3,mid);R(4,68,92,3,mid);B(45,49,13,15,trim);break;
 case"motor":B(0,12,100,88,metal);E(35,54,29,32,deep);E(35,54,24,27,mid);E(35,54,16,19,dark);for(let x=61;x<91;x+=8)R(x,22,4,60,dark);R(0,0,100,9,mid);for(let x of [8,83])B(x,0,10,18,metal);R(11,88,78,5,hi);break;
 case"pendulum":B(46,0,8,69,mid);E(50,72,28,28,deep);E(50,72,23,23,mid);E(50,72,18,18,hi);E(50,72,12,12,alt);break;
 case"crane":R(7,4,7,96,dark);R(7,4,2,96,hi);B(0,0,100,11,mid);for(let x=0;x<96;x+=15)P([[x,10],[x+3,10],[x+14,0],[x+11,0]],dark);R(72,10,2,50,metal);B(63,57,21,12,mid);P([[65,68],[68,80],[74,80],[78,70],[81,70],[77,85],[65,85],[61,68]],dark);break;
 case"scrap":for(let i=0;i<8;i++){let x=(i*17)%90,y=15+(i*29)%50;P([[x,y+20],[x+7,y],[x+22,y+3],[x+32,y+18],[x+27,y+37],[x+3,y+35]],i%2?dark:alt);R(x+6,y+7,16,3,mid);if(i%3===0)E(x+15,y+20,10,10,deep)}R(0,88,100,12,dark);
   for(const [x,y] of [[8,42],[34,58],[67,34]]) {
     stamp(rust,{a:trim,b:floor},x,y,2,2);
     P([[x,y+21],[x+8,y+13],[x+20,y+16],[x+16,y+18],[x+9,y+17]],metal);
   }
   break;
 case"factory":B(0,16,100,84,alt);for(let x=2;x<95;x+=18){B(x,29,14,33,deep);R(x+6,31,2,29,dark)}P([[0,16],[18,2],[36,16],[54,2],[72,16],[90,2],[100,10],[100,18]],dark);break;
 case"belt":B(0,24,100,60,metal);R(4,30,92,15,dark);for(let x=7;x<95;x+=12){E(x,51,5,15,deep);E(x,51,3,12,mid);R(x-1,44,2,13,hi)}R(0,24,100,3,hi);R(7,84,4,16,dark);R(89,84,4,16,dark);
   for(let x=9;x<89;x+=15){
     P([[x,65],[x+8,65],[x+2,77],[x-3,77]],trim);
     R(x,63,5,1,hi);
   }
   break;
 case"press":B(7,0,86,15,metal);B(42,15,16,43,mid);B(15,56,70,15,metal);for(let x=20;x<83;x+=12)P([[x,60],[x+6,60],[x+1,70],[x-5,70]],trim);R(10,11,6,89,dark);R(84,11,6,89,dark);break;
 case"coil":B(10,85,80,15,metal);R(45,17,10,70,dark);for(let y=16;y<84;y+=13){E(50,y,29,9,deep);E(50,y,26,6,mid);R(30,y-2,40,2,hi)}E(50,10,20,10,metal);E(50,8,13,5,hi);break;
 case"capsule":B(10,5,80,92,metal);R(18,18,64,65,deep);R(20,19,60,63,"#375c64");P([[22,20],[32,20],[27,77],[21,77]],"#7eaaa6");E(53,50,15,23,dark);E(53,37,10,9,mid);R(30,85,40,5,trim);break;
 case"lab":B(0,54,100,46,mid);B(0,49,100,10,metal);for(let x of [8,41,73]){R(x+7,6,6,18,metal);P([[x+7,22],[x+13,22],[x+20,45],[x+19,50],[x+1,50],[x,45]],dark);P([[x+8,27],[x+12,27],[x+17,45],[x+3,45]],x===41?"#b98e64":"#80aaa0");stamp(reflection,{h:hi},x+3,32,1.5,1.5);
   R(x+6,44,9,1,metal);R(x+9,37,2,2,hi);
   }break;
 case"cloud":for(let i=0;i<6;i++){let x=i*22-4,y=12+(i*23)%51;E(x+10,y+13,18,8,mid);E(x+13,y+8,12,8,hi);R(x,y+15,31,4,mid)}break;
 case"hull":B(0,0,100,100,alt);for(let y of [4,35,67,96]){R(0,y,100,2,dark);R(0,y+2,100,1,mid);for(let x=3;x<98;x+=11)bolt(x,y+5)}for(let x of [28,64])R(x,4,1,94,dark);
   P([[0,13],[25,7],[66,8],[100,17],[100,25],[65,16],[22,15],[0,20]],mid);
   P([[0,78],[24,82],[65,83],[100,73],[100,86],[65,94],[21,92],[0,88]],dark);
   stamp(rust,{a:trim,b:floor},68,52,2,2);
   break;
 case"propeller":E(50,50,48,48,dark);E(50,50,43,43,deep);for(let i=0;i<4;i++){let a=i*Math.PI/2,dx=Math.cos(a),dy=Math.sin(a),u=-dy*8,v=dx*8;P([[50+u,50+v],[50+dx*36+u,50+dy*36+v],[50+dx*42-u,50+dy*42-v],[50-u,50-v]],metal)}E(50,50,11,11,deep);E(50,50,7,7,hi);break;
 default:throw Error("Unknown prop "+name);
 }}
 function wall(i){
   ox=oy=0;sx=sy=1;
   if(style==="sky"){
     R(0,0,256,240,sky);
     for(const [height,color,offset] of [[120,dark,7],[155,alt,37]]){
       for(let x=-32;x<256;x+=32){
         const top=height-((x+64)*5+i*19+offset)%37;
         P([[x,208],[x,top+9],[x+8,top+9],[x+8,top],[x+23,top],
            [x+23,top+5],[x+34,top+5],[x+34,208]],color);
       }
     }
     if(level.stage==="2-1"){
       for(let j=0;j<20;j++) R((j*67+i*19)%256,(j*23+7)%92,1,1,hi);
     }
     return;
   }
   R(0,0,256,240,dark);
   const lightCenter=56+(i*59)%150;
   P([[lightCenter-27,19],[lightCenter+24,19],[lightCenter+78,153],
      [lightCenter+56,194],[lightCenter-86,194],[lightCenter-95,145]],alt);
   if(style==="brick"||style==="tile"){
     const stone=style==="brick";
     const rowHeight=stone?15:19;
     for(let row=0;row<12;row++){
       const y=20+row*rowHeight;
       if(y>=194) break;
       let x=stone&&row%2?-17:0;
       for(let column=0;x<256;column++){
         const width=stone?[25,33,40,29][(row+column*3+i)%4]:27;
         const height=Math.min(rowHeight-1,194-y);
         const lit=Math.abs(x+width/2-lightCenter)<60+(y-20)*.20;
         const shade=lit?(column%3===0?alt:base):((row+column)%4===0?alt:dark);
         P([[x,y+2],[x+2,y],[x+width-4,y],[x+width-1,y+2],
            [x+width-2,y+height],[x+1,y+height]],shade);
         if(lit&&(row+column)%3===0) R(x+3,y+1,width*.45,1,mid);
         if(stone&&(row*3+column+i)%5===0){
           P([[x+5,y+5],[x+13,y+4],[x+17,y+6],[x+10,y+7]],dark);
         }
         x+=width;
       }
     }
   }else{
     for(let x=-38+(i%3)*17;x<256;x+=76){
       P([[x,24],[x+67,24],[x+72,31],[x+72,184],[x+65,193],
          [x,193],[x-4,188],[x-4,30]],alt);
       const lit=Math.abs(x+34-lightCenter)<86;
       if(lit) P([[x+4,28],[x+65,28],[x+65,68],[x+48,137],
         [x+6,173],[x+4,151]],base);
       R(x+2,29,1,153,lit?mid:dark);
       R(x+68,33,2,149,deep);
     }
   }
   R(0,0,256,13,deep);R(0,13,256,5,dark);
   R(0,196,256,9,deep);R(0,196,256,2,alt);
 }
 function terrain(screen){ox=oy=0;sx=sy=1;let rows=screen.rows;for(let y=0;y<15;y++)for(let x=0;x<16;x++){let k=rows[y][x],X=x*16,Y=y*16;if(k==="~"){let wet=level.stage==="2-2";R(X,Y,16,16,wet?"#315a70":"#50373b");if(y===0||rows[y-1][x]!=="~"){R(X,Y,16,2,wet?"#8ec1be":"#d78d4f");R(X+2,Y+4,8,1,wet?"#62979e":"#a75e47")}R(X+(x*3+y*5)%9,Y+9,5,1,wet?"#5b9299":"#99604b");continue}if(k==="#"){let top=y===0||rows[y-1][x]!=="#",left=x===0||rows[y][x-1]!=="#",right=x===15||rows[y][x+1]!=="#";R(X,Y,16,16,deep);R(X+1,Y+1,14,14,floor);if(level.stage==="1-1"){R(X+2,Y+5,12,1,dark);R(X+5,Y+6,1,9,dark);R(X+9,Y+8,5,1,trim)}else if(["2-1","2-2","5-2"].includes(level.stage)){R(X+1,Y+8,14,1,dark);R(X+((x+y)%2?6:11),Y+9,1,6,dark);R(X+2,Y+2,12,1,trim)}else{R(X+2,Y+2,12,1,trim);R(X+2,Y+13,12,1,dark);bolt(X+3,Y+6);bolt(X+12,Y+11)}if(top){R(X,Y,16,2,edge);R(X,Y+2,16,2,trim);R(X,Y+4,16,1,dark)}if(left)R(X,Y+5,1,11,trim);if(right)R(X+15,Y+5,1,11,dark)}else if(k==="="){
   platform(X,Y,x===0||rows[y][x-1]!=="=",x===15||rows[y][x+1]!=="=");
 }}}
 if(scenes.length!==level.screens.length)throw Error(level.stage+" room count");
 for(let i=0;i<scenes.length;i++){parts=[];wall(i);for(let item of scenes[i].split(";")){let [name,x,y,w,h]=item.split(",");ox=+x;oy=+y;sx=+w/100;sy=+h/100;prop(name)}terrain(level.screens[i]);rooms.push(`<g transform="translate(${i%4*256} ${Math.floor(i/4)*240})">${parts.join("")}</g>`)}
 return `<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="1440" viewBox="0 0 1024 720" shape-rendering="crispEdges">${rooms.join("")}</svg>\n`;
}
const root=path.resolve(__dirname,"..");
const data=JSON.parse(JSON.parse(fs.readFileSync(path.join(root,"campaign_data.gd"),"utf8").match(/const SOURCE = (".*")\n/)[1]));
for(const l of data.levels)if(l.stage!=="1-2")fs.writeFileSync(path.join(root,"art/deluxe_"+l.stage+".svg"),render(l,layouts[l.stage],palettes[l.stage]));
