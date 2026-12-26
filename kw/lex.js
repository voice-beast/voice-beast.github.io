/* 念法表：中文用拼音、英文用 CMU 音標，回傳可能的念法（第一個最常見） */
(function(g){
const Z={零:'l íng',一:'y ī',二:'èr',三:'s ān',四:'s ì',五:'w ǔ',六:'l iù',七:'q ī',八:'b ā',九:'j iǔ',十:'sh í',百:'b ǎi',千:'q iān',萬:'w àn',兩:'l iǎng',上:'sh àng',下:'x ià',左:'z uǒ',右:'y òu',紅:'h óng',藍:'l án',綠:'l ǜ',黃:'h uáng',東:'d ōng',西:'x ī',南:'n án',北:'b ěi',億:'y ì'};
const EO='Z IH1 R OW0|W AH1 N|T UW1|TH R IY1|F AO1 R|F AY1 V|S IH1 K S|S EH1 V AH0 N|EY1 T|N AY1 N|T EH1 N|IH0 L EH1 V AH0 N|T W EH1 L V|TH ER1 T IY1 N|F AO1 R T IY1 N|F IH0 F T IY1 N|S IH0 K S T IY1 N|S EH1 V AH0 N T IY1 N|EY0 T IY1 N|N AY1 N T IY1 N'.split('|');
const ET='||T W EH1 N T IY0|TH ER1 T IY0|F AO1 R T IY0|F IH1 F T IY0|S IH1 K S T IY0|S EH1 V AH0 N T IY0|EY1 T IY0|N AY1 N T IY0'.split('|');
const EW={up:'AH1 P',down:'D AW1 N',left:'L EH1 F T',right:'R AY1 T',north:'N AO1 R TH',south:'S AW1 TH',east:'IY1 S T',west:'W EH1 S T',red:'R EH1 D',blue:'B L UW1',green:'G R IY1 N',yellow:'Y EH1 L OW0'},ZW={up:'上',down:'下',left:'左',right:'右',north:'北',south:'南',east:'東',west:'西',red:'紅',blue:'藍',green:'綠',yellow:'黃'};
const zs=s=>s.split('').map(c=>Z[c]).join(' '),D='零一二三四五六七八九';
function zn(n){if(n===0)return'零';if(n>=10000){const a=Math.floor(n/10000),b=n%10000;return(a===2?'兩':zn(a))+'萬'+(b?(b<1000?'零':'')+zn(b):'')}let s='',z=false;for(const [u,c] of [[1000,'千'],[100,'百'],[10,'十'],[1,'']]){const d=Math.floor(n/u);n%=u;if(d){if(z&&s)s+='零';z=false;s+=u===10&&d===1&&!s?'十':d===2&&u>=100?'兩'+c:D[d]+c}else if(s)z=true}return s}
function en(n){if(n<20)return EO[n];if(n<100)return ET[Math.floor(n/10)]+(n%10?' '+EO[n%10]:'');if(n<1000)return EO[Math.floor(n/100)]+' HH AH1 N D R AH0 D'+(n%100?' '+en(n%100):'');if(n<1e6)return en(Math.floor(n/1000))+' TH AW1 Z AH0 N D'+(n%1000?' '+en(n%1000):'');return en(Math.floor(n/1e6))+' M IH1 L Y AH0 N'+(n%1e6?' '+en(n%1e6):'')}
function say(x,lang){if(typeof x==='string'&&!/^\d+$/.test(x))return lang==='zh'?[Z[ZW[x]]]:[EW[x]];x=+x;
 if(lang==='zh'){const w=zn(x),o=[zs(w)];if(w.includes('十')&&x!==10)o.push(o[0].replace(/sh í/g,'s í'));if(w.includes('兩'))o.push(zs(w.replace(/兩/g,'二')));if(x>=100&&x<200)o.push(zs(w.slice(1)));if(/一[百千]/.test(w))o.push(o[0].replace(/y ī (b ǎi|q iān)/g,'y ì $1'));if(/0/.test(x)&&x>100&&x%100&&x<1000)o.push(zs(w.replace('零','')));if(x>=10&&x<1000)o.push(String(x).split('').map(d=>Z[D[+d]]).join(' '));return [...new Set(o)]}
 const o=[en(x)];if(x>=100&&x<200)o.push(o[0].replace('W AH1 N ',''));if(x>100&&x%100)o.push(o[0].replace('R AH0 D','R AH0 D AE1 N D'));if(x>=1000&&x<10000&&x%100&&Math.floor(x/100)%10)o.push(en(Math.floor(x/100))+' '+en(x%100));if(x>100&&x<1000&&x%100>=10)o.push(EO[Math.floor(x/100)]+' '+en(x%100));return o}
/* 會跟它搞混的其他答案 */
function rivals(x,lang){if(typeof x==='string'&&!/^\d+$/.test(x)){const g=[['up','down','left','right','north','south','east','west'],['red','blue','green','yellow']].find(a=>a.includes(x));return g.filter(w=>w!==x&&(!/north|south|east|west/.test(w)||/north|south|east|west/.test(x))).map(w=>[w,say(w,lang)[0]])}
 x=+x;const s=new Set();for(let i=1;i<=20;i++)s.add(i);for(const d of [1,2,3,10,20])for(const v of [x-d,x+d])if(v>0)s.add(v);if(x>20){s.add(x%10);s.add(x%100);s.add(Math.floor(x/10));s.add(10+x%10);s.add(Math.floor(x/10)*10);for(let t=2;t<10;t++)if(x<100)s.add(t*10+x%10)}s.delete(x);s.delete(0);return [...s].map(n=>[n,say(n,lang)[0]])}
g.KWL={say,rivals,zn};
})(typeof self==='undefined'?globalThis:self);
