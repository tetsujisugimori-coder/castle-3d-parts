import {catalogSha256, loadAssembly, saveAssembly} from './contract.mjs';
import {canonicalJson,parseUniqueJson} from './json-data.mjs';
import {MAX_IMPORT_BYTES} from './workshop-ui.mjs';

export async function createNormalWorkshopCatalog(originalCatalog, timberCatalog, ...additional) {
  // Keep the exact old merged catalog as an authorized import source.
  const prior = { ...originalCatalog, definitions: [...originalCatalog.definitions, ...timberCatalog.definitions] };
  if (new Set(prior.definitions.map(definition => definition.id)).size !== prior.definitions.length) {
    throw new Error('通常工房の部品IDが重複しています。');
  }
  const definitions = new Map(prior.definitions.map(d => [d.id, d]));
  const mergedPredecessors = [];
  for (const [index, source] of additional.entries()) {
    const ids = new Set();
    for (const definition of source.definitions) {
      const existing = definitions.get(definition.id);
      if (ids.has(definition.id) || (existing && canonicalJson(existing) !== canonicalJson(definition))) {
        throw new Error('通常工房の部品IDが重複しています。');
      }
      ids.add(definition.id);
      if (!existing) definitions.set(definition.id, definition);
    }
    if (index < additional.length - 1) {
      mergedPredecessors.push({ ...originalCatalog, definitions: [...definitions.values()] });
    }
  }
  const catalog = { ...originalCatalog, definitions: [...definitions.values()] };
  const sources = additional.length ? [originalCatalog, timberCatalog, prior, ...additional, ...mergedPredecessors] : [originalCatalog, timberCatalog];
  const sourceDigests = await Promise.all(sources.map(catalogSha256));
  async function rebind(text) {
    if (text.length > MAX_IMPORT_BYTES) return text;
    const saved = parseUniqueJson(text);
    const index = sources.findIndex((source, index) =>
      saved?.catalog_commit === source.baseline_commit && saved.catalog_sha256 === sourceDigests[index]);
    if (index === -1) return text;

    // Check the complete document against its trusted source before rebinding.
    const {catalog_sha256, ...assembly} = await loadAssembly(sources[index], text);
    assembly.catalog_commit = catalog.baseline_commit;
    return saveAssembly(catalog, assembly);
  }

  return {catalog, rebind};
}
