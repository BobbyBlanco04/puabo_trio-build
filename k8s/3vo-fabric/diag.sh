NS=n3xus-activation
DEP=n3xus-fabric-3vo
POD=$(kubectl -n $NS get pods -l app=$DEP -o jsonpath='{.items[0].metadata.name}')
echo "POD=$POD"
kubectl -n $NS get pod $POD -o wide
kubectl -n $NS get pod $POD -o jsonpath='{range .status.containerStatuses[*]}{.name} ready={.ready} restarts={.restartCount} {.state}{"\n"}{end}'
echo
for pair in "fabric 8791" "adapter 8766" "edge 8080"; do
  set -- $pair; C=$1; P=$2
  echo "===== $C : port $P ====="
  kubectl -n $NS exec $POD -c $C -- python3 -c "
import time,subprocess,sys
code=\"import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:$P/health',timeout=2).status==200 else 1)\"
for i in range(5):
    t=time.perf_counter(); r=subprocess.run([sys.executable,'-c',code],capture_output=True)
    print('  probe %.2fs rc=%d' % (time.perf_counter()-t, r.returncode))
try:
    import http.client
    t=time.perf_counter(); c=http.client.HTTPConnection('127.0.0.1',$P,timeout=2)
    c.request('GET','/health'); r=c.getresponse()
    print('  http.client %d in %.2fs' % (r.status, time.perf_counter()-t))
except Exception as e:
    print('  http.client FAILED', type(e).__name__, e)
" 2>&1
  echo "-- proxy env --"
  kubectl -n $NS exec $POD -c $C -- sh -c 'env | grep -i proxy || echo "  (none)"' 2>&1
  echo "-- cpu throttling --"
  kubectl -n $NS exec $POD -c $C -- sh -c 'grep -E "throttled|nr_periods" /sys/fs/cgroup/cpu.stat 2>/dev/null || echo "  unavailable"' 2>&1
  echo "-- logs --"
  kubectl -n $NS logs $POD -c $C --tail=15 2>&1
  echo
done
