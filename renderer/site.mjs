import {cpSync, mkdirSync, rmSync, existsSync} from 'node:fs';
rmSync('dist',{recursive:true,force:true});
mkdirSync('dist',{recursive:true});
for(const f of ['index.html']) if(existsSync(f)) cpSync(f,`dist/${f}`);
