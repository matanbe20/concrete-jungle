// Shop-sign lettering drawn at start-up. Wording is generic: these are not real shop names.
import * as THREE from 'three/webgpu';
const T = (c, aniso) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = aniso; return t; };
export function shopSigns() { // white lettering on black, used as a mask: 4 x 16 cells
  const c = document.createElement('canvas'); c.width = 2048; c.height = 1024; const x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, 2048, 1024); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle';
  const W = 'DELI & GROCERY,PHARMACY,COFFEE,PIZZA,NAILS,SHOE REPAIR,DRY CLEANERS,BAKERY,OPTICIAN,FLOWERS,WINE & SPIRITS,HARDWARE,BANK,JEWELRY,BOOKS,SALAD BAR,NOODLES,BARBER SHOP,ELECTRONICS,GIFTS,CAFE,STEAKHOUSE,SHOES,MENSWEAR,LUGGAGE,TAILOR,SUSHI,BAGELS,GALLERY,TOYS,NEWS,COPY & PRINT'.split(','), F = ['900 40px Arial', '700 40px Georgia', '600 42px "Arial Narrow"', 'italic 700 42px Georgia'];
  for (let i = 0; i < 64; i++) { x.font = F[(i * 7 + (i >> 4)) % 4]; x.fillText(W[i % 32], (i % 4 + .5) * 512, ((i >> 2) + .54) * 64, 470); } return T(c, 8);
}
