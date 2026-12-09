import Fastify from 'fastify';
import {safeFetch, validateUrl} from '@agustinpobletec/safe-fetch-guard';
import {publicFailure} from './http-error.mjs';

export function createFastifyApp() {
  const app = Fastify();
  app.get('/fetch', async (request, reply) => {
    const input = typeof request.query?.url === 'string' ? request.query.url : '';
    try {
      validateUrl(input);
      const fetched = await safeFetch(input);
      return reply.send({status: fetched.status});
    } catch (error) {
      const failure = publicFailure(error);
      return reply.code(failure.status).send({error: failure.code});
    }
  });
  return app;
}
