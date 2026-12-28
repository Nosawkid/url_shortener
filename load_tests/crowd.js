import http from 'k6/http';
import { Counter } from 'k6/metrics';
import exec from 'k6/execution';

const clicks = Number(__ENV.CLICKS);
const burst = __ENV.BURST === 'yes';
if (![1000, 3000, 6000].includes(clicks) || (burst && clicks !== 1000)) {
  throw Error('Use 1000, 3000 or 6000 clicks, or 1000 for the burst');
}
const correct = new Counter('correct');
const limited = new Counter('limited');
const serverErrors = new Counter('server_errors');
const transportErrors = new Counter('transport_errors');
export const options = {
  scenarios: {
    crowd: burst
      ? {executor:'per-vu-iterations', vus:1000, iterations:1, maxDuration:'15s'}
      : {executor:'constant-arrival-rate', rate:clicks, timeUnit:'30s',
         duration:'30s', preAllocatedVUs:80, maxVUs:250},
  },
  summaryTrendStats:['avg','med','p(95)','p(99)','max'],
};
export default function () {
  const id = exec.scenario.iterationInTest % 100;
  const r = http.get('http://127.0.0.1:18081/bench'+id, {
    redirects:0, timeout:'5s', tags:{name:'local redirect'},
  });
  correct.add(r.status===302 && r.headers.Location==='https://example.com/'+id ? 1 : 0);
  limited.add(r.status===429 ? 1 : 0);
  serverErrors.add(r.status>=500 ? 1 : 0);
  transportErrors.add(r.status===0 ? 1 : 0);
}
export function handleSummary(d) {
  const count = k => d.metrics[k]?.values.count || 0;
  return {stdout: JSON.stringify({
    elapsed_ms:d.state.testRunDurationMs, requests:count('http_reqs'),
    success:count('correct'), dropped:count('dropped_iterations'),
    limited:count('limited'), serverErrors:count('server_errors'),
    transportErrors:count('transport_errors'), latency:d.metrics.http_req_duration.values
  })+'\n'};
}
