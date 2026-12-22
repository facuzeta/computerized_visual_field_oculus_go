// Genera en esta Mac los audios que no se distribuyen con el proyecto (voces de macOS, solo para uso personal).
// Requiere node y ffmpeg. Uso, desde la carpeta del proyecto: node tools/voces_macos.mjs
import fs from 'fs'; import os from 'os'; import path from 'path'; import vm from 'vm'; import { execFileSync } from 'child_process';
const c = { window: {}, console }; vm.createContext(c);
vm.runInContext(fs.readFileSync('app/exam.js', 'utf8') + ';globalThis.V = typeof VF !== "undefined" ? VF : window.VF', c);
const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'voz-')), 'v.aiff');
const clip = (voz, texto, out) => {
  execFileSync('say', ['-v', voz, '-r', '165', '-o', tmp, texto]);
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-i', tmp, '-ac', '1', '-ar', '24000', '-b:a', '48k', out]);
  console.log(out);
};
fs.mkdirSync('app/es/audio', { recursive: true });
for (const [k, t] of Object.entries(c.V.TEXT.es.speech)) clip('Paulina', t, `app/es/audio/${k}.mp3`);
clip('Samantha', c.V.TEXT.en.speech.resume, 'app/audio/resume.mp3');
