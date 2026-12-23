/** node --import ./tools/cablecar/shim.mjs …   What src/core expects of a browser when it runs in node: a page address and a worker that unpacks files (done here in the same thread). */
globalThis.document ??= { baseURI: 'file:///' };
globalThis.Worker ??= class { async postMessage({ id, url }) { const { unpack } = await import('../../src/core/unpack.ts'); try { this.onmessage({ data: { id, m: await unpack(url) } }); } catch (e) { this.onmessage({ data: { id, error: e.message } }); } } };
