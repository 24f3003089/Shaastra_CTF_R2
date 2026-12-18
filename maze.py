#!/usr/bin/env python3
import socket, time, sys, random, re, json

HOST, PORT = "34.100.195.217", 5002
MOVES = {'w':(0,1), 's':(0,-1), 'a':(-1,0), 'd':(1,0)}
OPP   = {'w':'s', 's':'w', 'a':'d', 'd':'a'}

def run_once(run_id):
    """One maze attempt. Returns (flag, log) or (None, log)."""
    sock = socket.create_connection((HOST, PORT))
    sock.settimeout(3.0)
    buf = b""
    log = []

    def recv_until(prompt=b"Move> "):
        nonlocal buf
        while prompt not in buf:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    return buf.decode(errors="replace")  # EOF
                buf += chunk
            except socket.timeout:
                return buf.decode(errors="replace")
        out, _, buf = buf.partition(prompt)
        return out.decode(errors="replace")

    def send_move(m):
        nonlocal buf
        try:
            sock.sendall(m.encode())
        except Exception as e:
            return False
        time.sleep(0.12)
        return True

    def parse_exits(text):
        m = re.search(r"exits:\s*(\d+)", text)
        return int(m.group(1)) if m else None

    banner = recv_until()
    log.append(("BANNER", banner.strip()))
    start_exits = parse_exits(banner)
    if start_exits is None:
        sock.close()
        return None, log

    pos = (0, 0)
    maze = {pos: {"exits": start_exits, "open": set(), "blocked": set(), "tested": set()}}
    path = []
    flag = None
    alive = True
    steps = 0

    def try_move(m):
        nonlocal alive
        if not send_move(m):
            alive = False
            return ("dead", None)
        resp = recv_until()
        log.append((m, resp.strip()))
        if "Shaastra{" in resp:
            return ("flag", resp)
        if "trapped" in resp.lower():
            alive = False
            return ("trapped", resp)
        if "Blocked" in resp or "wall" in resp.lower():
            return ("blocked", None)
        if "Moved" in resp:
            return ("moved", parse_exits(resp))
        if resp.strip() == "":
            alive = False
            return ("dead", None)
        return ("other", resp)

    while alive and steps < 400 and not flag:
        steps += 1
        cur = maze[pos]

        # Build candidate list: unexplored directions only
        dirs = ['w','a','s','d']
        random.shuffle(dirs)
        # Prioritize backtracking (reverse of last move) to keep safe subgraph tight
        came_from = OPP[path[-1]] if path else None
        cands = [m for m in dirs if m not in cur["tested"]]
        if came_from and came_from in cands:
            cands.remove(came_from)
            cands.insert(0, came_from)  # try backtrack first? No — only if no unexplored forward
        # Actually: probe unexplored first (to make progress), backtrack only if none
        cands_unexplored = [m for m in cands if m != came_from]
        order = cands_unexplored if cands_unexplored else ([came_from] if came_from else [])

        moved = False
        for m in order:
            if m in cur["tested"]:
                continue
            r, data = try_move(m)
            cur["tested"].add(m)
            if r == "flag":
                flag = data
                moved = True
                break
            if r == "trapped" or r == "dead":
                # run over
                moved = True
                break
            if r == "blocked":
                cur["blocked"].add(m)
                continue
            if r == "moved":
                cur["open"].add(m)
                dx, dy = MOVES[m]
                npos = (pos[0]+dx, pos[1]+dy)
                if npos not in maze:
                    maze[npos] = {"exits": data, "open": {OPP[m]}, "blocked": set(), "tested": set()}
                else:
                    maze[npos]["open"].add(OPP[m])
                pos = npos
                path.append(m)
                moved = True
                break

        if not moved:
            # no unexplored and no backtrack available -> stuck
            break

    sock.close()
    return flag, log

if __name__ == "__main__":
    for i in range(1, 201):
        print(f"\n=== RUN {i} ===", flush=True)
        flag, log = run_once(i)
        for k, v in log[-8:]:  # print tail
            print(f"  {k}: {v}", flush=True)
        if flag:
            print("\n*** FLAG FOUND ***")
            print(flag)
            sys.exit(0)
    print("\nNo flag after 200 runs.")