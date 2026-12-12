// Regenerate original cellar artwork from the campaign's exact authored maps.
// Node.js, no npm dependencies. Usage: node pixel/tools/generate_cellar_art.js
const fs = require("node:fs");
const path = require("node:path");
function generateCellar(level){
  const W=256,H=240,COL=4,ROW=3,S=2;
  const P={outline:"#261a36",dark:"#39263e",mortar:"#503145",stone:"#795249",stone2:"#996253",stone3:"#ba805e",shadow:"#583149",amber:"#d4a36a",light:"#f7cf8e",wood:"#704333",wood2:"#a36a42",wood3:"#c78b51",red:"#8e4c40",iron:"#4e5353",iron2:"#84918a",bottle:"#3d6250",glass:"#6f9670"};
  let out=[],g=[];
  const n=v=>Math.round(v*2)/2;
  const rect=(x,y,w,h,c)=>{if(w>0&&h>0)g.push(`<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" fill="${c}"/>`)};
  const poly=(pts,c)=>g.push(`<polygon points="${pts.map(([x,y])=>n(x)+","+n(y)).join(" ")}" fill="${c}"/>`);
  const ellipse=(x,y,rx,ry,c)=>g.push(`<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${c}"/>`);
  function brickwall(i){
    rect(0,0,W,H,P.dark);
    rect(0,17,W,191,"#633d48");
    const shades=["#6d4550","#75484f","#82504e","#5e3549","#7b514f"];
    for(let y=18;y<208;y+=12){let row=(y-18)/12;for(let x=(row%2?-15:0);x<256;x+=30){
      let xx=Math.max(0,x),ww=Math.min(256,x+29)-xx;
      rect(xx,y,ww,11,shades[(row*7+Math.floor((x+30)/30)*3+i)%5]);
      if(row%3!==1) rect(xx+2,y+1,ww*.55,1,"#a96c54");
      poly([[xx,y+8],[xx+ww*.4,y+9],[xx+ww-1,y+8],[xx+ww-1,y+11],[xx,y+11]],P.shadow);
      if((x+row*13+i*11)%4===0&&ww>8){rect(xx+5,y+5,4,0.5,"#5b403b");rect(xx+10,y+7,2,1,"#a96c54")}
    }}
    rect(0,0,256,15,P.outline);rect(0,12,256,5,P.stone);rect(0,17,256,2,P.stone3);
    rect(0,198,256,6,"#4c3434");rect(0,198,256,1,"#815647");
    for(let x=8;x<256;x+=48){rect(x,4,32,1,"#79594c");rect(x,7,32,2,"#49353a")}
  }
  function arch(x,y,w,h,kind){
    // Stepped voussoirs rather than a thin outline: large recessed masonry vault.
    const inset=9, cap=Math.round(w*.34);
    const outer=[[x,y+h],[x,y+cap],[x+5,y+cap-11],[x+13,y+9],[x+Math.round(w*.35),y+2],[x+w-Math.round(w*.35),y+2],[x+w-13,y+9],[x+w-5,y+cap-11],[x+w,y+cap],[x+w,y+h]];
    poly(outer,P.stone3);
    const inner=[[x+inset,y+h],[x+inset,y+cap+2],[x+inset+5,y+cap-9],[x+inset+12,y+15],[x+Math.round(w*.35),y+11],[x+w-Math.round(w*.35),y+11],[x+w-inset-12,y+15],[x+w-inset-5,y+cap-9],[x+w-inset,y+cap+2],[x+w-inset,y+h]];
    poly(inner,"#30213c");
    rect(x+inset,y+cap+8,w-2*inset,h-cap-8,"#422b42");
    for(let yy=y+cap+10;yy<y+h;yy+=14){rect(x+inset,yy,w-2*inset,1,"#30262e");rect(x+inset+((yy-y)%28?19:8),yy+1,1,13,"#30262e")}
    for(let yy=y+cap+7;yy<y+h;yy+=15){rect(x,yy,inset,2,P.shadow);rect(x+w-inset,yy,inset,2,P.shadow);rect(x+1,yy+2,2,11,"#ab7c5c")}
    poly([[x+Math.round(w/2)-5,y],[x+Math.round(w/2)+5,y],[x+Math.round(w/2)+4,y+12],[x+Math.round(w/2)-4,y+12]],"#b88d65");
    for(const [a,b] of [[.17,.20],[.29,.10],[.71,.10],[.83,.20]]){let xx=x+w*a,yy=y+w*b;poly([[xx-1,yy],[xx+1,yy],[xx+4,yy+8],[xx+2,yy+9]],P.shadow)}
    if(kind==="grate"){for(let xx=x+inset+5;xx<x+w-inset;xx+=9){rect(xx,y+cap+12,3,h-cap-12,"#695851");rect(xx,y+cap+12,1,h-cap-12,"#8a6c58")}rect(x+inset,y+h-17,w-2*inset,3,"#695851")}
    if(kind==="tunnel"){rect(x+inset+4,y+h-22,w-2*inset-8,20,P.outline);poly([[x+inset+3,y+h],[x+w-inset-3,y+h],[x+w/2+12,y+h-28],[x+w/2-12,y+h-28]],"#4c3a39")}
  }
  function lantern(x,y){
    // Concentrated warm highlights on the wall; only a small bright core.
    poly([[x-25,y+27],[x-11,y+9],[x+11,y+9],[x+25,y+27],[x+31,y+48],[x-31,y+48]],"#9b543c");
    poly([[x-15,y+25],[x-8,y+13],[x+8,y+13],[x+15,y+25],[x+19,y+40],[x-19,y+40]],"#c87d45");
    rect(x-2,y-14,4,15,"#4b3835");rect(x-9,y,18,3,P.outline);
    poly([[x-9,y+3],[x+9,y+3],[x+6,y+19],[x-6,y+19]],P.outline);
    poly([[x-6,y+5],[x+6,y+5],[x+4,y+17],[x-4,y+17]],"#e8aa57");
    rect(x-2,y+7,4,8,"#f9d79b");rect(x-7,y+20,14,2,P.outline);
  }
  function barrel(x,y,w,h,variant=0){
    // Large rounded staves, dark hoops, bung and perspective end.
    let colors=variant?["#412b31","#734035","#995842","#bf8055"]:["#412f30","#714737","#9b6742","#c18a57"];
    const body=[[x+w*.15,y],[x+w*.85,y],[x+w*.96,y+h*.18],[x+w,y+h*.46],[x+w*.97,y+h*.78],[x+w*.83,y+h],[x+w*.17,y+h],[x+w*.03,y+h*.78],[x,y+h*.46],[x+w*.04,y+h*.18]];
    poly(body,colors[0]);
    poly(body.map(([xx,yy])=>[x+w/2+(xx-x-w/2)*.91,y+h/2+(yy-y-h/2)*.94]),colors[1]);
    poly([[x+w*.22,y+3],[x+w*.57,y+3],[x+w*.69,y+h*.45],[x+w*.56,y+h-3],[x+w*.2,y+h-3],[x+w*.1,y+h*.45]],colors[2]);
    for(let j=1;j<7;j++){let xx=x+w*j/8;poly([[xx,y+4],[xx+((j<4)?-3:3),y+h/2],[xx,y+h-4],[xx+1,y+h-4],[xx+((j<4)?-2:4),y+h/2],[xx+1,y+4]],colors[0]);}
    ellipse(x+w/2,y+4,w*.35,h*.12,colors[0]);ellipse(x+w/2,y+4,w*.31,h*.08,colors[2]);
    rect(x+w*.28,y+3,w*.38,1,colors[3]);
    for(let yy of [y+h*.24,y+h*.72]){poly([[x+1,yy-2],[x+w*.5,yy+2],[x+w-1,yy-2],[x+w-1,yy+4],[x+w*.5,yy+8],[x+1,yy+4]],"#494143");poly([[x+2,yy-2],[x+w*.5,yy+2],[x+w-2,yy-2],[x+w-2,yy],[x+w*.5,yy+4],[x+2,yy]],"#8d7b69");for(let xx of [x+5,x+w*.5,x+w-6])rect(xx,yy+2,1.5,1.5,"#b6a48b")}
    ellipse(x+w*.61,y+h*.52,3.5,3.5,colors[0]);ellipse(x+w*.61,y+h*.52,2,2,colors[3]);
    for(const [gx,gy,length] of [[.25,.33,.13],[.34,.40,.10],[.46,.57,.17],[.26,.84,.09]]){
      const grainX=x+w*gx, grainY=y+h*gy;
      poly([[grainX,grainY],[grainX+w*length*.7,grainY-1],
        [grainX+w*length,grainY],[grainX+w*length*.6,grainY+1]],colors[3]);
      rect(grainX+w*.025,grainY+2,w*length*.65,1,colors[0]);
    }
    rect(x+w*.22,y+h*.39,w*.09,2,colors[3]);
  }
  function bottle(x,y,w,h,c){
    rect(x+w*.33,y,w*.34,h*.25,"#b09a73");rect(x+w*.26,y+1,w*.48,2,"#7a6350");
    poly([[x+w*.27,y+h*.2],[x+w*.73,y+h*.2],[x+w*.73,y+h*.36],[x+w,y+h*.49],[x+w,y+h],[x,y+h],[x,y+h*.49],[x+w*.27,y+h*.36]],"#2c3534");
    poly([[x+w*.32,y+h*.24],[x+w*.68,y+h*.24],[x+w*.68,y+h*.38],[x+w*.87,y+h*.5],[x+w*.87,y+h-1],[x+1,y+h-1],[x+1,y+h*.5],[x+w*.32,y+h*.38]],c);
    rect(x+2,y+h*.49,1,h*.38,"#9f9b72");rect(x+2,y+h*.65,w-4,h*.18,"#b7a079");rect(x+3,y+h*.72,w-6,1,"#71574a");
  }
  function rack(x,y,w,h,rows=3,mode=0){
    rect(x-2,y-2,w+4,h+4,"#33262b");rect(x,y,w,h,"#654637");
    rect(x+4,y+4,w-8,h-8,"#3e3033");
    let gap=(h-9)/rows;
    for(let j=0;j<rows;j++){let yy=y+4+j*gap;rect(x+4,yy+1,w-8,1,"#6e5040");
      for(let xx=x+8,k=0;xx<x+w-10;xx+=13,k++){if((k+j+mode)%5!==0)bottle(xx,yy+gap-24-(k%2)*2,9,21+(k%2)*2,["#5d7350","#57766a","#815044","#6f653e"][(k+j+mode)%4]);}
      rect(x+3,yy+gap-3,w-6,4,"#876043");rect(x+3,yy+gap-3,w-6,1,"#af8056");rect(x+3,yy+gap+1,w-6,2,"#372831");
    }
    for(const xx of [x,x+w-5]){rect(xx,y,5,h,"#885a3d");rect(xx,y,1,h,"#b17f53");for(let yy=y+8;yy<y+h;yy+=21)rect(xx+2,yy,1,2,"#4e3830")}
    rect(x,y,w,4,"#a67446");rect(x,y,w,1,"#c28d5a");
  }
  function pipe(x,y,w,vertical=false){
    if(vertical){rect(x,y,10,w,"#333439");rect(x+2,y,7,w,"#596161");rect(x+2,y,1,w,"#9b9b80");for(let yy=y+5;yy<y+w;yy+=30){rect(x-2,yy,14,5,"#45484b");rect(x-2,yy,14,1,"#8b8b76")}}
    else{rect(x,y,w,10,"#323338");rect(x,y+2,w,7,"#5b6460");rect(x,y+2,w,1,"#8c9782");for(let xx=x+6;xx<x+w;xx+=34){rect(xx,y-2,5,14,"#484c4e");rect(xx,y-2,1,14,"#9b9b80")}}
  }
  function sign(x,y,w,code){
    rect(x,y,w,15,"#34262c");rect(x+1,y+1,w-2,12,"#99724e");rect(x+3,y+3,w-6,9,"#594137");
    // Hand-cut block numerals for cellar bin signs, no dependency on fonts.
    let masks={"1":["010","110","010","010","111"],"2":["110","001","010","100","111"],"3":["110","001","010","001","110"],"4":["101","101","111","001","001"],"5":["111","100","110","001","110"],"6":["011","100","111","101","111"],"7":["111","001","010","010","010"],"8":["111","101","111","101","111"],"9":["111","101","111","001","110"]};
    let pat=masks[String(code)]||masks["1"];for(let yy=0;yy<5;yy++)for(let xx=0;xx<3;xx++)if(pat[yy][xx]==="1")rect(x+w/2-3+xx*2,y+2+yy*2,2,2,"#c5a376");
  }
  function floor(screen,i){
    let rows=screen.rows;
    for(let y=0;y<15;y++)for(let x=0;x<16;x++){let k=rows[y][x],X=x*16,Y=y*16;if(k==="~"){rect(X,Y,16,16,"#30272d");continue}if(k==="#"){
      const top=y===0||rows[y-1][x]!=="#";
      rect(X,Y,16,16,"#352b2f");rect(X+1,Y+1,14,14,top?"#9a7354":"#795844");
      rect(X+1,Y+1,14,1,top?"#e9b879":"#a77b54");rect(X+1,Y+14,14,1,"#49342f");
      rect(X+7,Y+7,1,7,"#563b33");rect(X+1,Y+7,14,1,"#563b33");rect(X+2,Y+2,2,4,"#b98b60");
      if(top){rect(X,Y,16,2,"#f1c58a");rect(X,Y+2,16,1,"#aa794a")}
      if(x===0||rows[y][x-1]!=="#")rect(X,Y+3,1,13,"#c49462");
      if(x===15||rows[y][x+1]!=="#")rect(X+15,Y+3,1,13,"#382d30");
    }else if(k==="="){
      rect(X,Y,16,6,"#523a32");rect(X,Y,16,2,"#f0c687");rect(X,Y+2,16,2,"#bd8550");rect(X,Y+4,16,1,"#7f5238");
      if(x===0||rows[y][x-1]!=="=")poly([[X+1,Y+6],[X+8,Y+6],[X+1,Y+12]],"#7c5841");
      if(x===15||rows[y][x+1]!=="=")poly([[X+8,Y+6],[X+15,Y+6],[X+15,Y+12]],"#7c5841");
    }}
  }
  for(const [i,screen] of level.screens.entries()){
    g=[];brickwall(i);
    switch(screen.id){
      case "S01":arch(13,28,95,162,"tunnel");arch(140,32,95,159,"grate");pipe(119,17,166,true);lantern(123,48);sign(37,111,24,1);barrel(163,128,45,57);barrel(205,142,38,47,1);break;
      case "S02":arch(6,23,118,177);arch(132,23,118,177);lantern(127,30);barrel(16,87,68,93);barrel(85,106,38,62,1);barrel(145,90,82,102,1);sign(183,61,24,2);break;
      case "S03":arch(4,26,96,173);rack(14,46,87,139,4,2);rack(114,24,135,156,5,1);lantern(106,25);sign(165,183,25,3);break;
      case "S04":arch(10,30,102,169);arch(142,30,104,169);barrel(20,54,57,64,1);barrel(6,116,65,75);barrel(63,113,51,78,1);barrel(150,66,59,65);barrel(135,126,56,66,1);barrel(191,120,59,74);lantern(127,30);break;
      case "S05":arch(36,25,184,177,"grate");pipe(0,22,43);pipe(214,22,42);pipe(20,22,153,true);lantern(28,66);lantern(228,66);sign(116,43,24,5);break;
      case "S06":arch(4,24,135,176);arch(153,28,98,165);barrel(10,108,58,80);barrel(57,85,72,103,1);barrel(128,115,54,73);rack(181,39,66,146,4,3);lantern(151,37);sign(86,50,24,6);break;
      case "S07":rack(7,29,69,158,4,0);arch(80,23,96,177,"tunnel");rack(179,33,70,153,4,2);pipe(0,16,256);lantern(127,49);barrel(93,143,45,43,1);break;
      case "S08":arch(14,26,105,171,"tunnel");pipe(133,18,169,true);pipe(139,18,117);rack(147,39,59,140,4,1);arch(212,51,40,141,"grate");lantern(130,48);sign(74,54,23,8);break;
      case "B01":arch(5,24,119,174);rack(14,38,104,145,4,1);arch(132,24,119,174);rack(143,37,97,145,4,3);lantern(128,30);sign(116,106,24,9);break;
      default:throw Error("Unhandled room "+screen.id)
    }
    floor(screen,i);
    out.push(`<g transform="translate(${(i%COL)*W} ${Math.floor(i/COL)*H})">${g.join("")}</g>`);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${COL*W*S}" height="${ROW*H*S}" viewBox="0 0 ${COL*W} ${ROW*H}" shape-rendering="crispEdges">${out.join("")}</svg>\n`;
}
const root=path.resolve(__dirname,"..");
const source=fs.readFileSync(path.join(root,"campaign_data.gd"),"utf8");
const data=JSON.parse(JSON.parse(source.match(/const SOURCE = (".*")\n/)[1]));
const level=data.levels.find(l=>l.stage==="1-2");
fs.writeFileSync(path.join(root,"art/cellar_deluxe.svg"),generateCellar(level));
