import subprocess


def get_piplist_packages():
    """获取当前环境中 pip 安装的所有包"""
    output = subprocess.check_output(["pip", "list", "--format=columns"]).decode("utf-8").splitlines()
    pip_packages = [line.split()[0] for line in output[2:]]
    return pip_packages


def get_pipfreeze_packages():
    """获取当前环境中 pip 安装的所有包（包含版本）"""
    output = subprocess.check_output(["pip", "freeze"]).decode("utf-8").splitlines()
    pip_packages = [line.split("==")[0] for line in output if "==" in line]
    return pip_packages


def get_condalist_packages():
    """获取当前conda环境中安装的包"""
    packages = []
    output = subprocess.check_output(["conda", "list"]).decode("utf-8").splitlines()
    packages = [line.split()[0] for line in output[3:]]
    return packages


def get_condalist_pypi_packages():
    """获取当前conda环境中通过pip安装的包"""
    pip_packages = []
    output = subprocess.check_output(["conda", "list"]).decode("utf-8").splitlines()
    for line in output:
        if line.strip() == "" or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 4 and parts[3].lower() == "pypi":
            pip_packages.append(parts[0])
    return pip_packages


def get_strictly_pip_installed_packages():
    """返回当前conda环境中通过 pip 安装的包（非conda）"""
    pip_freeze = subprocess.check_output(["pip", "freeze"]).decode("utf-8").splitlines()
    pip_set = {line.split("==")[0] for line in pip_freeze if "==" in line}

    conda_list = subprocess.check_output(["conda", "list"]).decode("utf-8").splitlines()
    conda_pip = {line.split()[0] for line in conda_list if len(line.split()) >= 4 and line.split()[3].lower() == "pypi"}

    return sorted(pip_set & conda_pip)


def check_conda_forge_availability(package):
    """检查包是否可以从conda-forge安装"""
    try:
        output = subprocess.check_output(["conda", "search", package, "-c", "conda-forge"], stderr=subprocess.DEVNULL).decode("utf-8")
        return True if package in output else False
    except subprocess.CalledProcessError:
        return False


def main():
    pip_packages = get_condalist_pypi_packages()
    if not pip_packages:
        print("✅ 当前环境中没有 pip 安装的包。环境很干净。")
        return

    print(f"🔍 发现 {len(pip_packages)} 个 pip 安装的包：\n")
    for pkg in pip_packages:
        available = check_conda_forge_availability(pkg)
        if available:
            print(f"✔️  {pkg} —— ✅ 可用 conda-forge 替代安装")
        else:
            print(f"❌  {pkg} —— ❗ Conda-forge 无此包，需保留 pip")


if __name__ == "__main__":
    # main()
    p0 = get_piplist_packages()
    p1 = get_pipfreeze_packages()
    print(len(p0), len(p1), set(p0) - set(p1))
    p3 = get_condalist_packages()
    print(len(p3), set(p0) - set(p3))
    # p11 = get_strictly_pip_installed_packages()
    # print(p11)
    # p2 = get_raw_pip_packages1()
    # print(p1, p2, p1 == p2)
