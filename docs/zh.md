# CasePeel

改完一个 Python 函数，现有测试全过了。哪些输入会让新旧版本给出不同结果？CasePeel 从已有样例出发，自动寻找差异、缩小输入，再把结果写成可以提交到项目里的回归测试。

[![三个时钟问题回放](clocks.webp)](clocks.md)

我们从九个能通过的输入出发，在 PyBot、Babel 和 Arrow 的历史版本上分别复现了已知问题。随后独立检查了三个限定范围内的全部 81 个输入，修复前有 34 个输入出现差异，修复后为 0。PyBot 使用的是 PR #31 中的补丁。[复现步骤和原始记录](clocks.md)

## 快速体验

需要 Python 3.9 或以上版本。直接运行只依赖标准库。

```sh
git clone https://github.com/caimingshuo/casepeel.git
cd casepeel
python3 -m casepeel demo
```

演示函数交换列表首尾元素。改写后的函数通过了三个已有样例，但输入 `[0]` 时会返回 `[0, 0]`。

## 试试仓库里的折扣函数

```sh
python3 -m casepeel check examples/pricing.py:discount \
  --against examples/pricing.py:original \
  --valid examples/pricing.py:valid \
  --from-tests examples/test_pricing.py \
  --html report.local.html --write-test test_discount.py
```

规则是每满 100 分优惠 5 分。三个原始例子都是整百。工具会先发现 99 分时结果不同，再缩小到 51 分。此时新版提前返回了 5 分优惠。运行 `python3 test_discount.py` 就能复现。修复后再跑一遍即可验证。

## 放到自己的项目里

用 `python -m pip install .` 安装后，在自己的 Git 仓库中运行以下命令。把路径和函数名替换成实际值。

```sh
casepeel check pricing.py:discount --against HEAD \
  --from-tests tests/test_pricing.py \
  --write-test tests/test_discount_regression.py
```

- `--against HEAD` 读取上次提交的同名文件，也可以指定另一个 `文件.py:函数名`。
- `--from-tests` 静态提取 `assert discount(100) == 5` 等断言中的字面量位置参数。期望值由参考函数提供。也可以用 `--seed '[100]'` 手动传入一组参数。
- `--budget` 默认 256，包含被跳过的输入及缩小反例的尝试。返回码 0 表示本轮没发现差异，1 表示发现差异，2 表示出错或没有可用参考结果。
- 只对可信赖、结果确定的同步函数运行。工具在本地进程里执行两个版本的代码，历史版本只读取目标文件，依赖沿用当前环境。报告和测试中会保留输入与输出。
- 参考函数抛异常时跳过该输入。候选函数单独抛异常时记为差异。提交测试前先核实哪种行为符合需求。局部搜索无法保证找到所有错误或全局最小反例。

[英文文档和 Python API](../README.md) · [PyBot 复现实例](pybot.md) · [贡献指南](../CONTRIBUTING.md)
