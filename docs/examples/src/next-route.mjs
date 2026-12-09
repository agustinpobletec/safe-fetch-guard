import {safeFetch, validateUrl} from '@agustinpobletec/safe-fetch-guard';
import {publicFailure} from './http-error.mjs';

export const runtime = 'nodejs';

export async function GET(request) {
  const input = new URL(request.url).searchParams.get('url') ?? '';
  try {
    validateUrl(input);
    const fetched = await safeFetch(input);
    return Response.json({status: fetched.status});
  } catch (error) {
    const failure = publicFailure(error);
    return Response.json({error: failure.code}, {status: failure.status});
  }
}
