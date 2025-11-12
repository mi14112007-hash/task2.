#!/usr/bin/env python3
import configparser
import argparse
import sys
from collections import deque

class DependencyGraph:
    def __init__(self):
        self.graph = {}
    
    def add_dependency(self, pkg, dep):
        if pkg not in self.graph:
            self.graph[pkg] = []
        if dep not in self.graph[pkg]:
            self.graph[pkg].append(dep)
    
    def bfs_with_filters(self, start, max_depth, exclude_substr):
        visited = set()
        result = {}
        queue = deque([(start, 0)])
        
        while queue:
            current, depth = queue.popleft()
            if current in visited or depth > max_depth:
                continue
            visited.add(current)
            
            if exclude_substr and exclude_substr in current:
                continue
                
            if current not in result:
                result[current] = []
                
            if current in self.graph:
                for dep in self.graph[current]:
                    if dep not in visited:
                        result[current].append(dep)
                        queue.append((dep, depth + 1))
        return result

class CargoRepository:
    def __init__(self, repo_url):
        self.repo_url = repo_url.rstrip('/')
    
    def get_package_dependencies(self, package, version):
        if self.repo_url.startswith('file://'):
            filepath = self.repo_url[7:]
            return self._parse_test_file(filepath, package)
        return []
    
    def _parse_test_file(self, filepath, package):
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and '->' in line:
                        parts = line.split('->')
                        pkg_name = parts[0].strip().split('@')[0]
                        if pkg_name == package:
                            deps = [p.strip().split('@')[0] for p in parts[1].split(',')]
                            return deps
        except FileNotFoundError:
            print(f"Файл {filepath} не найден")
        return []

def bfs_build_graph(repo, start_package, max_depth, exclude_substr):
    """BFS с рекурсией для построения графа зависимостей"""
    graph = DependencyGraph()
    visited = set()
    
    def bfs_recursive(current_level, current_depth):
        """Рекурсивная функция BFS"""
        if current_depth > max_depth or not current_level:
            return
        
        next_level = []
        
        for pkg in current_level:
            if pkg in visited:
                continue
            visited.add(pkg)
            
            # Получаем зависимости для текущего пакета
            deps = repo.get_package_dependencies(pkg, "")
            
            for dep in deps:
                # Применяем фильтр по подстроке
                if exclude_substr and exclude_substr in dep:
                    continue
                
                # Добавляем зависимость в граф
                graph.add_dependency(pkg, dep)
                
                # Добавляем в следующий уровень, если не посещали
                if dep not in visited:
                    next_level.append(dep)
        
        # Рекурсивный вызов для следующего уровня
        bfs_recursive(next_level, current_depth + 1)
    
    # Запускаем BFS с начального пакета
    bfs_recursive([start_package], 0)
    return graph

def check_for_cycles(graph):
    """Проверка наличия циклических зависимостей в графе"""
    def dfs_cycle_check(node, visited, recursion_stack):
        visited.add(node)
        recursion_stack.add(node)
        
        if node in graph:
            for neighbor in graph[node]:
                if neighbor not in visited:
                    if dfs_cycle_check(neighbor, visited, recursion_stack):
                        return True
                elif neighbor in recursion_stack:
                    return True
        
        recursion_stack.remove(node)
        return False
    
    visited = set()
    for node in graph:
        if node not in visited:
            recursion_stack = set()
            if dfs_cycle_check(node, visited, recursion_stack):
                return True
    return False

def main():
    parser = argparse.ArgumentParser(description='Этап 3: Основные операции')
    parser.add_argument('--config', required=True, help='Путь к INI-файлу')
    args = parser.parse_args()
    
    config = configparser.ConfigParser()
    config.read(args.config)
    config_dict = dict(config['DEFAULT'])
    
    package = config_dict.get('package_name', 'serde')
    repo_url = config_dict.get('repository_url', 'file://test_repo.txt')
    max_depth = int(config_dict.get('max_depth', 3))
    exclude_substr = config_dict.get('exclude_substring', '')
    
    print("=== ЭТАП 3: ОСНОВНЫЕ ОПЕРАЦИИ ===")
    print(f"Алгоритм: BFS с рекурсией")
    print(f"Максимальная глубина: {max_depth}")
    if exclude_substr:
        print(f"Фильтр пакетов: исключаем '{exclude_substr}'")
    
    repo = CargoRepository(repo_url)
    
    # Используем BFS с рекурсией вместо DFS
    print("\nПостроение графа с помощью BFS с рекурсией...")
    graph = bfs_build_graph(repo, package, max_depth, exclude_substr)
    
    # Получаем отфильтрованный граф для вывода
    filtered_graph = graph.bfs_with_filters(package, max_depth, exclude_substr)
    
    print("\nПолный граф зависимостей:")
    if filtered_graph:
        for pkg, deps in filtered_graph.items():
            if deps:
                print(f"  {pkg} -> {', '.join(deps)}")
    else:
        print("  Граф пуст или все зависимости отфильтрованы")
    
    # Проверка на циклические зависимости
    print(f"\nПроверка циклических зависимостей:")
    has_cycles = check_for_cycles(graph.graph)
    if has_cycles:
        print("  Обнаружены циклические зависимости")
    else:
        print("  Циклические зависимости не обнаружены")
    
    # Демонстрация BFS порядка (уровни)
    print(f"\nПорядок обхода BFS (по уровням):")
    levels = {}
    queue = deque([(package, 0)])
    visited_bfs = set()
    
    while queue:
        current, depth = queue.popleft()
        if current in visited_bfs:
            continue
        visited_bfs.add(current)
        
        if depth not in levels:
            levels[depth] = []
        levels[depth].append(current)
        
        if current in graph.graph:
            for dep in graph.graph[current]:
                if dep not in visited_bfs:
                    queue.append((dep, depth + 1))
    
    for depth in sorted(levels.keys()):
        print(f"  Уровень {depth}: {', '.join(levels[depth])}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())