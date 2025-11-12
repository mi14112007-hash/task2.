#!/usr/bin/env python3
import configparser
import argparse
import sys
import os

class CargoRepository:
    def __init__(self, repo_url):
        self.repo_url = repo_url.rstrip('/')
    
    def get_package_dependencies(self, package, version):
        if self.repo_url.startswith('file://'):
            filepath = self.repo_url[7:]
            return self._parse_test_file(filepath, package, version)
        return []
    
    def _parse_test_file(self, filepath, package, version):
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and '->' in line:
                        parts = line.split('->')
                        pkg_info = parts[0].strip()
                        # Разделяем имя пакета и версию
                        if '@' in pkg_info:
                            pkg_name, pkg_ver = pkg_info.split('@')
                        else:
                            pkg_name, pkg_ver = pkg_info, ''
                        
                        if pkg_name == package and (not version or pkg_ver == version):
                            deps = [p.strip() for p in parts[1].split(',')]
                            # Убираем версии для чистоты вывода
                            clean_deps = [d.split('@')[0] for d in deps]
                            return clean_deps
        except FileNotFoundError:
            print(f"Файл {filepath} не найден")
        return []

def main():
    parser = argparse.ArgumentParser(description='Этап 2: Сбор данных')
    parser.add_argument('--config', required=True, help='Путь к INI-файлу')
    args = parser.parse_args()
    
    config = configparser.ConfigParser()
    config.read(args.config)
    config_dict = dict(config['DEFAULT'])
    
    package = config_dict.get('package_name', 'serde')
    repo_url = config_dict.get('repository_url', 'file://test_repo.txt')
    version = config_dict.get('package_version', '1.0')
    
    print("=== ЭТАП 2: СБОР ДАННЫХ ===")
    print(f"Поиск зависимостей для {package} версии {version}")
    
    repo = CargoRepository(repo_url)
    deps = repo.get_package_dependencies(package, version)
    
    print(f"Прямые зависимости пакета {package}:")
    for dep in deps:
        print(f"  - {dep}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())