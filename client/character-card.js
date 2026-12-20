// Portable appearance-only card. No dialogue, memory, permissions, or executable content.
export const CARD_FORMAT = 'riruru-character-card';
export const CARD_VERSION = 1;

const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value) && Object.getPrototypeOf(value) === Object.prototype;
const keysOnly = (value, allowed) => Object.keys(value).every(key => allowed.includes(key));

export function createCharacterCard(name, look) {
  if (typeof name !== 'string' || !name.trim() || name.length > 70) throw Error('Enter a character name under 70 characters.');
  if (!plain(look) || !plain(look.materials)) throw Error('Invalid appearance.');
  if (look.imports?.length) throw Error('Remove imported wearables before exporting a portable card.');
  const appearance = {};
  for (const key of ['materials', 'hairLength', 'hairVolume', 'headSize', 'outfit', 'hairstyle', 'footwear', 'accessories']) {
    if (look[key] !== undefined) appearance[key] = structuredClone(look[key]);
  }
  return parseCharacterCard({format:CARD_FORMAT, version:CARD_VERSION, name:name.trim(), base:'crimson-orchid', appearance});
}

export function parseCharacterCard(card) {
  if (!plain(card) || !keysOnly(card, ['format','version','name','base','appearance'])) throw Error('Invalid character card fields.');
  if (card.format !== CARD_FORMAT || card.version !== CARD_VERSION || card.base !== 'crimson-orchid') throw Error('Unsupported character card or avatar base.');
  if (typeof card.name !== 'string' || !card.name.trim() || card.name.length > 70) throw Error('Invalid character name.');
  const look = card.appearance;
  if (!plain(look) || !keysOnly(look, ['materials','hairLength','hairVolume','headSize','outfit','hairstyle','footwear','accessories']) || !plain(look.materials)) throw Error('Invalid card appearance.');
  if (Object.keys(look.materials).length > 512) throw Error('Too many material changes.');
  for (const [id, value] of Object.entries(look.materials)) {
    if (!/^(0|[1-9]\d{0,3})$/.test(id) || !plain(value) || !keysOnly(value,['color','visible','roughness'])) throw Error('Invalid card material.');
    if (value.color !== undefined && (typeof value.color !== 'string' || !/^#[0-9a-f]{6}$/i.test(value.color))) throw Error('Invalid material color.');
    if (value.visible !== undefined && typeof value.visible !== 'boolean') throw Error('Invalid material visibility.');
    if (value.roughness !== undefined && (!Number.isFinite(value.roughness) || value.roughness < .05 || value.roughness > 1)) throw Error('Invalid material roughness.');
  }
  for (const [key,min,max] of [['hairLength',.85,1.15],['hairVolume',.94,1.08],['headSize',.94,1.06]]) {
    if (look[key] !== undefined && (!Number.isFinite(look[key]) || look[key] < min || look[key] > max)) throw Error('Invalid '+key+'.');
  }
  if (look.hairLength === undefined || look.hairVolume === undefined) throw Error('Incomplete appearance.');
  for (const [key,values] of [['outfit',['orchid','formal']],['hairstyle',['original','bob']],['footwear',['original','sneakers']]]) {
    if (look[key] !== undefined && !values.includes(look[key])) throw Error('Unsupported '+key+'.');
  }
  if (look.accessories !== undefined && (!plain(look.accessories) || Object.entries(look.accessories).some(([key,value]) => !['locket','earrings','rings','glasses','rose','ornament'].includes(key) || typeof value !== 'boolean'))) throw Error('Invalid accessories.');
  return structuredClone(card);
}
