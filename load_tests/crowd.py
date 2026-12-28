"""From the repo root, run python3 load_tests/crowd.py after building the local API image."""
import json, os, subprocess, time, uuid
from urllib.request import urlopen

project = 'crowd' + uuid.uuid4().hex[:8]
compose = ['docker','compose','-p',project,'-f','load_tests/crowd.yml']
def run(*args):
    return subprocess.check_output(compose + list(args), text=True).strip()
def sql(query):
    return run('exec','-T','db','psql','-U','postgres','-At','-c',query)
def count():
    return int(sql('select count(*) from clicks'))
print(project, flush=True)
try:
    run('up','-d','--pull','never')
    for _ in range(30):
        try:
            with urlopen('http://127.0.0.1:18081/health',timeout=2) as r:
                if r.status == 200: break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError(run('logs','--tail','12','api'))
    sql("""insert into urls (slug,original_link,is_active)
        select 'bench'||i,'https://example.com/'||i,true from generate_series(0,99) i""")
    for clicks,burst in [(1000,'no'),(3000,'no'),(6000,'no'),(1000,'yes')]:
        before = count()
        job = subprocess.Popen(['k6','run','--quiet','--no-usage-report',
            '-e',f'CLICKS={clicks}','-e',f'BURST={burst}','load_tests/crowd.js'],
            stdout=subprocess.PIPE,text=True)
        samples=[]
        while job.poll() is None:
            samples.append(run('stats','--no-stream','--format','{{.Name}} {{.CPUPerc}} {{.MemUsage}}'))
        output = job.communicate()[0]
        if job.returncode: raise RuntimeError(output)
        result=json.loads(output)
        time.sleep(1)
        result.update(target=clicks,burst=burst,recorded=count()-before)
        print(json.dumps(result),flush=True)
        print('samples',len(samples),flush=True)
        for service in ['api','db','redis']:
            rows=[line.split() for sample in samples for line in sample.splitlines() if service in line]
            if rows:
                cpu=[float(row[1].rstrip('%')) for row in rows]
                print(service,'mean/peak CPU',round(sum(cpu)/len(cpu),2),max(cpu),'peak MiB',max(float(row[2].split('MiB')[0]) for row in rows),flush=True)
        if result['success'] < 0.95*clicks or result['latency']['p(95)']>2000:
            break
finally:
    run('down','-v')
