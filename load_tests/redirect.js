import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const rateLimited = new Counter('rate_limited');
const successfulRedirects = new Counter('successful_redirects');

const slug = __ENV.SLUG;

if (!slug || !/^[a-zA-Z0-9]+$/.test(slug)) {
    throw new Error('Provide a valid local test slug');
}

export const options = {
    scenarios: {
        redirects: {
            executor: 'constant-arrival-rate',
            rate: Number(__ENV.RATE || 1),
            timeUnit: '1s',
            duration: '30s',
            preAllocatedVUs: 10,
            maxVUs: 50,
        },
    },

    thresholds: {
        http_req_duration: ['p(95)<200'],
        checks: ['rate>0.99'],
        dropped_iterations: ['count==0'],
    },
};

export default function () {
    const response = http.get(
        `http://localhost:8000/${slug}`,
        {
            redirects: 0,
            timeout: '5s',
        }
    );

    const success = check(response, {
        'returns 302': (r) => r.status === 302,
        'correct destination': (r) =>
            r.headers.Location === 'https://example.com/',
    });

    rateLimited.add(response.status === 429 ? 1 : 0);
    successfulRedirects.add(success ? 1 : 0);
}
