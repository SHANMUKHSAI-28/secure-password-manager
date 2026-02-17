import sys
import random

# Solution for Minimum Holes
# Uses BFS for partition finding, Internal Wall Validation, and Graph Matching

# Increase recursion depth just in case
sys.setrecursionlimit(20000)

def solve():
    # Read all input from stdin
    try:
        input_data = sys.stdin.read().split()
    except Exception:
        return

    if not input_data:
        return

    iterator = iter(input_data)

    try:
        # 1. Parse Box Dimensions
        # n = width (x range), m = height (y range)
        n_str = next(iterator, None)
        if n_str is None: return
        n = int(n_str)
        m = int(next(iterator)) 
        
        try:
            num_lines_str = next(iterator, None)
            if num_lines_str is None:
                num_lines = 0
            else:
                num_lines = int(num_lines_str)
        except StopIteration:
            num_lines = 0
            
        # 2. Initialize Wall Grids
        # v_walls[x][y] = True means vertical wall at x, covering row y (between x-1 and x)
        # h_walls[x][y] = True means horizontal wall at y, covering col x (between y-1 and y)
        v_walls = [[False for _ in range(m)] for _ in range(n + 1)]
        h_walls = [[False for _ in range(m + 1)] for _ in range(n)]
        
        for _ in range(num_lines):
            x1 = int(next(iterator))
            y1 = int(next(iterator))
            x2 = int(next(iterator))
            y2 = int(next(iterator))
            
            if x1 == x2: # Vertical Wall
                start_y, end_y = min(y1, y2), max(y1, y2)
                # range excludes end_y, which matches coordinate logic
                # e.g., 4 to 8 covers rows 4, 5, 6, 7
                for k in range(start_y, end_y):
                    if 0 <= x1 <= n and 0 <= k < m:
                        v_walls[x1][k] = True
            else: # Horizontal Wall
                start_x, end_x = min(x1, x2), max(x1, x2)
                for k in range(start_x, end_x):
                    if 0 <= y1 <= m and 0 <= k < n:
                        h_walls[k][y1] = True

        # 3. Identify Partitions (BFS)
        partition_map = [[-1 for _ in range(m)] for _ in range(n)]
        partitions = [] 
        p_id_counter = 0
        
        for i in range(n):
            for j in range(m):
                if partition_map[i][j] == -1:
                    current_cells = []
                    # Iterative BFS
                    q = [(i, j)]
                    partition_map[i][j] = p_id_counter
                    current_cells.append((i, j))
                    
                    idx = 0
                    while idx < len(q):
                        cx, cy = q[idx]
                        idx += 1
                        
                        # Check 4 neighbors
                        # Right (cx+1, cy)
                        if cx + 1 < n and not v_walls[cx+1][cy]:
                            if partition_map[cx+1][cy] == -1:
                                partition_map[cx+1][cy] = p_id_counter
                                current_cells.append((cx+1, cy))
                                q.append((cx+1, cy))
                                
                        # Left (cx-1, cy)
                        if cx - 1 >= 0 and not v_walls[cx][cy]:
                            if partition_map[cx-1][cy] == -1:
                                partition_map[cx-1][cy] = p_id_counter
                                current_cells.append((cx-1, cy))
                                q.append((cx-1, cy))
                                
                        # Up (cx, cy+1)
                        if cy + 1 < m and not h_walls[cx][cy+1]:
                            if partition_map[cx][cy+1] == -1:
                                partition_map[cx][cy+1] = p_id_counter
                                current_cells.append((cx, cy+1))
                                q.append((cx, cy+1))
                                
                        # Down (cx, cy-1)
                        if cy - 1 >= 0 and not h_walls[cx][cy]:
                            if partition_map[cx][cy-1] == -1:
                                partition_map[cx][cy-1] = p_id_counter
                                current_cells.append((cx, cy-1))
                                q.append((cx, cy-1))
                    
                    partitions.append(current_cells)
                    p_id_counter += 1
        
        # 4. Validate Partitions
        for cells in partitions:
            if not cells: continue
            
            # A. Bounding Box Check
            xs = [c[0] for c in cells]
            ys = [c[1] for c in cells]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            
            width = max_x - min_x + 1
            height = max_y - min_y + 1
            
            if len(cells) != width * height:
                print("Invalid")
                return
            
            # B. Internal Wall Check (Fix for Example 2)
            # A valid rectangular partition cannot have internal walls separating its cells.
            cell_set = set(cells)
            for cx, cy in cells:
                # Check Right Neighbor
                if (cx + 1, cy) in cell_set:
                    if v_walls[cx+1][cy]: # If a wall exists between adjacent same-partition cells
                        print("Invalid")
                        return
                # Check Up Neighbor
                if (cx, cy + 1) in cell_set:
                    if h_walls[cx][cy+1]:
                        print("Invalid")
                        return

        num_partitions = len(partitions)
        
        if num_partitions <= 1:
            print(0)
            return

        # 5. Build Adjacency Graph
        adj = [set() for _ in range(num_partitions)]
        
        # Scan boundaries to find shared walls between Different partitions
        # Vertical walls check
        for x in range(1, n):
            for y in range(m):
                if v_walls[x][y]:
                    p1 = partition_map[x-1][y]
                    p2 = partition_map[x][y]
                    if p1 != -1 and p2 != -1 and p1 != p2:
                        adj[p1].add(p2)
                        adj[p2].add(p1)
                        
        # Horizontal walls check
        for y in range(1, m):
            for x in range(n):
                if h_walls[x][y]:
                    p1 = partition_map[x][y-1]
                    p2 = partition_map[x][y]
                    if p1 != -1 and p2 != -1 and p1 != p2:
                        adj[p1].add(p2)
                        adj[p2].add(p1)
        
        adj = [list(s) for s in adj]
        
        # 6. Maximum Matching
        # Randomized Greedy + Augmenting Paths
        best_matching_size = 0
        nodes = list(range(num_partitions))
        
        iterations = 60
        
        for _ in range(iterations):
            random.shuffle(nodes)
            match = [-1] * num_partitions
            curr_matching = 0
            
            # Greedy Phase
            for u in nodes:
                if match[u] == -1:
                    nbrs = adj[u][:]
                    random.shuffle(nbrs)
                    for v in nbrs:
                        if match[v] == -1:
                            match[u] = v
                            match[v] = u
                            curr_matching += 1
                            break
            
            # Augmentation Phase
            improved = True
            while improved:
                improved = False
                free_nodes = [u for u in range(num_partitions) if match[u] == -1]
                random.shuffle(free_nodes)
                
                for u in free_nodes:
                    if match[u] != -1: continue
                    
                    nbrs_u = adj[u]
                    found_aug = False
                    for v in nbrs_u:
                        w = match[v]
                        if w != -1:
                            # Try to find alternating path u-v-w-z
                            nbrs_w = adj[w]
                            for z in nbrs_w:
                                if match[z] == -1 and z != u:
                                    # Augment
                                    match[u] = v
                                    match[v] = u
                                    match[w] = z
                                    match[z] = w
                                    curr_matching += 1
                                    improved = True
                                    found_aug = True
                                    break
                        if found_aug: break
            
            if curr_matching > best_matching_size:
                best_matching_size = curr_matching
                if best_matching_size * 2 >= num_partitions - 1:
                    break

        # 7. Result
        ans = num_partitions - best_matching_size
        print(ans)

    except StopIteration:
        return

if __name__ == '__main__':
    solve()