import {catalogSha256, loadAssembly, saveAssembly} from './contract.mjs';
import {parseUniqueJson} from './json-data.mjs';
import {MAX_IMPORT_BYTES} from './workshop-ui.mjs';

export async function createNormalWorkshopCatalog(originalCatalog, timberCatalog) {
  const sources = [originalCatalog, timberCatalog];
  const sourceDigests = await Promise.all(sources.map(catalogSha256));
  const catalog = {
    ...originalCatalog,
    definitions: sources.flatMap(source => source.definitions),
  };
  if (new Set(catalog.definitions.map(definition => definition.id)).size !== catalog.definitions.length) {
    throw new Error('通常工房の部品IDが重複しています。');
  }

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
