import { fileURLToPath } from 'node:url';

export async function resolve(specifier, context, next) {
  try {
    return await next(specifier, context);
  } catch (err) {
    console.error(`[RESOLVE-FAIL] ${JSON.stringify(specifier)}\n  from: ${context.parentURL}\n  ${err.code || ''} ${String(err.message).slice(0, 160)}`);
    throw err;
  }
}
