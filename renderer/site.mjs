import {cpSync, mkdirSync, rmSync} from 'node:fs';
rmSync('dist',{recursive:true,force:true});
mkdirSync('dist',{recursive:true});
const outputSkip = /(^|\/)output\/(blender-|avatar-probe|caption-probe|stills|v2\/diag)/;
for(const path of ['index.html','preview.html','kit','vendor','assets','story.json','camera.md','style.md','README_DELIVERY.md','qa','output']) {
  const filter = path === 'assets'
    ? p => !/(^|\/)(hannah|sophia)\.glb$/.test(p.replace(/\\/g,'/'))
    : path === 'output'
      ? p => !outputSkip.test(p.replace(/\\/g,'/'))
      : () => true;
  cpSync(path,`dist/${path}`,{recursive:true,filter});
}
cpSync('_references/zach_films/STUDY.md','dist/_references/zach_films/STUDY.md',{recursive:true});
