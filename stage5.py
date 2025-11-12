#!/usr/bin/env python3
import configparser
import argparse
import sys
import subprocess
import os
from collections import deque

class DependencyGraph:
    def __init__(self):
        self.graph = {}
    
    def add_dependency(self, pkg, dep):
        if pkg not in self.graph:
            self.graph[pkg] = []
        if dep not in self.graph[pkg]:
            self.graph[pkg].append(dep)
    
    def generate_graphviz(self, start, max_depth, exclude_substr):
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
        
        dot = "digraph Dependencies {\n"
        dot += "    rankdir=TB;\n"
        dot += "    node [shape=box];\n"
        
        for pkg in result:
            dot += f'    "{pkg}";\n'
        
        for pkg, deps in result.items():
            for dep in deps:
                dot += f'    "{pkg}" -> "{dep}";\n'
        
        dot += "}"
        return dot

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

def build_graph_for_package(repo, package, max_depth, exclude_substr):
    graph = DependencyGraph()
    visited = set()
    
    def build(pkg, depth=0):
        if depth > max_depth or pkg in visited:
            return
        visited.add(pkg)
        deps = repo.get_package_dependencies(pkg, "")
        for dep in deps:
            if exclude_substr and exclude_substr in dep:
                continue
            graph.add_dependency(pkg, dep)
            build(dep, depth + 1)
    
    build(package)
    return graph

def generate_png_from_dot(dot_file, png_file):
    """Генерирует PNG из DOT файла"""
    try:
        result = subprocess.run(
            ['dot', '-Tpng', dot_file, '-o', png_file],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            print(f"  Создан: {png_file}")
            return True
        else:
            print(f"  Ошибка при создании {png_file}: {result.stderr}")
            return False
    except FileNotFoundError:
        print(f"  Graphviz не установлен. Установите: brew install graphviz")
        return False
    except subprocess.TimeoutExpired:
        print(f"  Таймаут при создании {png_file}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Этап 5: Визуализация')
    parser.add_argument('--config', required=True, help='Путь к INI-файлу')
    args = parser.parse_args()
    
    config = configparser.ConfigParser()
    config.read(args.config)
    config_dict = dict(config['DEFAULT'])
    
    package = config_dict.get('package_name', 'serde')
    repo_url = config_dict.get('repository_url', 'file://test_repo.txt')
    max_depth = int(config_dict.get('max_depth', 3))
    exclude_substr = config_dict.get('exclude_substring', '')
    
    print("=== ЭТАП 5: ВИЗУАЛИЗАЦИЯ ===")
    
    repo = CargoRepository(repo_url)
    
    # Основной пакет
    print(f"\n1. ВИЗУАЛИЗАЦИЯ ДЛЯ ПАКЕТА: {package}")
    graph = build_graph_for_package(repo, package, max_depth, exclude_substr)
    
    dot_code = graph.generate_graphviz(package, max_depth, exclude_substr)
    print("Graphviz диаграмма:")
    print(dot_code)
    
    with open('dependency_graph.dot', 'w') as f:
        f.write(dot_code)
    print("\nGraphviz код сохранен в dependency_graph.dot")
    
    # Демонстрация для трех различных пакетов
    print(f"\n2. ДЕМОНСТРАЦИЯ ДЛЯ ТРЕХ РАЗЛИЧНЫХ ПАКЕТОВ")
    test_packages = ['serde', 'serde_derive', 'serde_json']
    
    for pkg in test_packages:
        print(f"\n--- Пакет: {pkg} ---")
        test_graph = build_graph_for_package(repo, pkg, max_depth, exclude_substr)
        
        test_dot = test_graph.generate_graphviz(pkg, max_depth, exclude_substr)
        print("Graphviz код:")
        print(test_dot)
        
        with open(f'dependency_{pkg}.dot', 'w') as f:
            f.write(test_dot)
        print(f"Сохранено: dependency_{pkg}.dot")
    
    # Построение PNG изображений
    print(f"\n3. ПОСТРОЕНИЕ PNG ИЗОБРАЖЕНИЙ")
    
    # Генерируем PNG для всех DOT файлов
    dot_files = [
        'dependency_graph.dot',
        'dependency_serde.dot', 
        'dependency_serde_derive.dot',
        'dependency_serde_json.dot'
    ]
    
    png_created = False
    for dot_file in dot_files:
        png_file = dot_file.replace('.dot', '.png')
        if generate_png_from_dot(dot_file, png_file):
            png_created = True
    
    # Показ изображений
    print(f"\n4. ПОКАЗ ИЗОБРАЖЕНИЙ")
    if png_created:
        print("  PNG изображения успешно созданы:")
        for dot_file in dot_files:
            png_file = dot_file.replace('.dot', '.png')
            if os.path.exists(png_file):
                print(f"    - {png_file}")
        
        # Пытаемся открыть основное изображение
        try:
            if os.name == 'posix':  # macOS или Linux
                os.system(f'open dependency_graph.png 2>/dev/null || xdg-open dependency_graph.png 2>/dev/null || echo "Откройте файл вручную: dependency_graph.png"')
            elif os.name == 'nt':  # Windows
                os.system(f'start dependency_graph.png')
            else:
                print("  Откройте файл вручную: dependency_graph.png")
        except:
            print("  Откройте файл вручную: dependency_graph.png")
    else:
        print("  PNG файлы не созданы. Установите Graphviz:")
        print("    macOS: brew install graphviz")
        print("    Ubuntu: sudo apt-get install graphviz")
        print("    Windows: choco install graphviz")
    
    # Сравнение с штатными инструментами
    print(f"\n5. СРАВНЕНИЕ СО ШТАТНЫМИ ИНСТРУМЕНТАМИ")
    print("Наш инструмент использует BFS с ограничением глубины.")
    print("Штатные инструменты могут давать другие результаты из-за:")
    print("- Разного алгоритма разрешения зависимостей")
    print("- Учета семантического версионирования")
    print("- Оптимизации дублирующихся зависимостей")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())