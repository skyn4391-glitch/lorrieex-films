import {cpSync, mkdirSync} from 'node:fs';
mkdirSync('dist',{recursive:true});
for(const path of ['index.html','preview.html','kit','vendor','assets','story.json','camera.md','style.md','README_DELIVERY.md','qa','output']) {
  const filter = path === 'assets'
    ? p => !/assets\/avatars\/(hannah|sophia)\.glb$/.test(p)
    : p => !/^output\/(blender-|avatar-probe|caption-probe|v2\/diag)/.test(p);
  cpSync(path,`dist/${path}`,{recursive:true,filter});
}
cpSync('_references/zach_films/STUDY.md','dist/_references/zach_films/STUDY.md',{recursive:true});
