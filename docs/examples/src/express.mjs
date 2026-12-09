import express from 'express';
import {safeFetch, validateUrl} from '@agustinpobletec/safe-fetch-guard';
import {publicFailure} from './http-error.mjs';

export function createExpressApp() {
  const app = express();
  app.get('/fetch', async (request, response) => {
    const input = typeof request.query.url === 'string' ? request.query.url : '';
    try {
      validateUrl(input);
      const fetched = await safeFetch(input);
      response.json({status: fetched.status});
    } catch (error) {
      const failure = publicFailure(error);
      response.status(failure.status).json({error: failure.code});
    }
  });
  return app;
}
