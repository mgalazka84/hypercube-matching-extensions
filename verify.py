"""Verify every certificate independently of how the paths were found."""
import argparse
from collections import Counter
import gzip
from pathlib import Path
import statistics


def open_text(path):
    return gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(instances_file, paths_file):
    instances = []
    profiles = Counter()
    distance_classes = Counter()
    with open_text(instances_file) as file:
        for index, line in enumerate(file):
            a, b, *packed = map(int, line.split())
            check(len(packed) == 31, f'wrong matching size in {index}')
            edges = set()
            matched = set()
            directions = Counter()
            for code in packed:
                x, y = divmod(code, 64)
                check(0 <= x < 64 and 0 <= y < 64 and (x ^ y).bit_count() == 1,
                      f'noncube edge in {index}')
                check(x not in matched and y not in matched, f'not a matching in {index}')
                matched.update([x, y])
                edges.add(tuple(sorted((x, y))))
                directions[(x ^ y).bit_length() - 1] += 1
            check(set(range(64)) - matched == {a, b}, f'wrong holes in {index}')
            check(len(directions) == 6 and min(directions.values()) >= 4,
                  f'wrong direction profile in {index}')
            profile = tuple(sorted(directions.values()))
            profiles[profile] += 1
            distance_classes[(a ^ b).bit_count()] += 1
            expected = {tuple(sorted((u, v))) for u in (a, b) for v in range(64)
                        if (u ^ v).bit_count() % 2 == 1}
            check(len(expected) == 63, f'wrong number of terminal pairs in {index}')
            instances.append((edges, expected))
    attempts = []
    used = Counter()
    with open_text(paths_file) as file:
        for line_num, line in enumerate(file, 1):
            index, u, v, count, *path = map(int, line.split())
            check(0 <= index < len(instances), f'wrong index on witness {line_num}')
            edges, expected = instances[index]
            pair = tuple(sorted((u, v)))
            check(pair in expected, f'duplicated or unexpected pair on witness {line_num}')
            check(len(path) == 64 and set(path) == set(range(64)),
                  f'path is not spanning and simple on witness {line_num}')
            check((path[0], path[-1]) == (u, v), f'wrong ends on witness {line_num}')
            steps = {tuple(sorted(pair)) for pair in zip(path, path[1:])}
            check(all((x ^ y).bit_count() == 1 for x, y in steps),
                  f'noncube path edge on witness {line_num}')
            check(edges <= steps, f'missing matching edge on witness {line_num}')
            check(count >= 1, f'invalid attempt count on witness {line_num}')
            expected.remove(pair)
            attempts.append(count)
            used[index] += 1
    check(bool(instances) and all(not expected for _, expected in instances), 'missing certificates')
    print(f'Matchings: {len(instances)}; undirected terminal pairs per matching: 63')
    print('Nonadjacent hole distances:', dict(sorted(distance_classes.items())))
    print('Sorted coordinate frequency profiles:', dict(sorted(profiles.items())))
    print(f'Verified Hamilton paths: {len(attempts)}; invalid/missing: 0')
    print(f'Reported independent completion attempts: total {sum(attempts)}, '
          f'median {statistics.median(attempts):g}, max {max(attempts)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('instances', type=Path)
    parser.add_argument('certificates', type=Path)
    args = parser.parse_args()
    verify(args.instances, args.certificates)
