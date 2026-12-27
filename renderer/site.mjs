import {cpSync, mkdirSync, rmSync, existsSync} from 'node:fs';
rmSync('dist',{recursive:true,force:true});
mkdirSync('dist',{recursive:true});
for(const f of ['index.html','preview.html','story.json','camera.md','style.md','README.md','README_DELIVERY.md']) {
  if(existsSync(f)) cpSync(f,`dist/${f}`);
}
for(const d of ['kit','vendor','qa']) {
  if(existsSync(d)) cpSync(d,`dist/${d}`,{recursive:true});
}
if(existsSync('_references/zach_films/STUDY.md')) {
  mkdirSync('dist/_references/zach_films',{recursive:true});
  cpSync('_references/zach_films/STUDY.md','dist/_references/zach_films/STUDY.md');
}
// only the three Rocketbox avatars the web preview loads
mkdirSync('dist/assets/avatars',{recursive:true});
for(const f of ['mei.glb','priya.glb','olivia.glb']) {
  if(existsSync(`assets/avatars/${f}`)) cpSync(`assets/avatars/${f}`,`dist/assets/avatars/${f}`);
}
if(existsSync('assets/fonts')) cpSync('assets/fonts','dist/assets/fonts',{recursive:true});
// deliverables referenced by the landing page
for(const f of ['lorrieex-mai-linhi-short.mp4','poster.jpg']) {
  if(existsSync(`output/${f}`)) {
    mkdirSync('dist/output',{recursive:true});
    cpSync(`output/${f}`,`dist/output/${f}`);
  }
}
if(existsSync('output/test/hero.jpg')) {
  mkdirSync('dist/output/test',{recursive:true});
  cpSync('output/test/hero.jpg','dist/output/test/hero.jpg');
}
if(existsSync('output/v2/stills')) {
  mkdirSync('dist/output/v2',{recursive:true});
  cpSync('output/v2/stills','dist/output/v2/stills',{recursive:true});
}
for(const f of ['render-report.txt','audio-report.txt','captions.ass','captions.srt']) {
  if(existsSync(`output/v2/${f}`)) {
    mkdirSync('dist/output/v2',{recursive:true});
    cpSync(`output/v2/${f}`,`dist/output/v2/${f}`);
  }
}
