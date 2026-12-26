import {cpSync, mkdirSync} from 'node:fs';
mkdirSync('dist',{recursive:true});
for(const path of ['index.html','preview.html','kit','vendor','assets','story.json','camera.md','style.md','README_DELIVERY.md','qa','output']) {
  cpSync(path,`dist/${path}`,{recursive:true,filter:p=>!/^output\/(blender-|v2\/diag)/.test(p)});
}
cpSync('_references/zach_films/STUDY.md','dist/_references/zach_films/STUDY.md',{recursive:true});
