# BacktestAudit

**Does tomorrow’s price change yesterday’s signal?**

检查 Python 策略中潜在的未来数据泄漏。Python 3.10+，只用标准库。在仓库根目录运行以下命令。

```bash
python -m backtestaudit examples/suspicious.py
python -m backtestaudit examples/trailing.py --json
python -m unittest discover -s tests
```

第一份策略的第 2、3、4 行分别触发 BT001 负周期、BT002 居中窗口、BT003 向后填充。第二份只使用滞后价格，输出空列表。加 `--fail-on-findings` 可用于 CI，有发现返回 1，输入错误返回 2。

## 用截断数据重跑

```python
from backtestaudit import prefix_check
prices = [10, 14, 9]
print(prefix_check(lambda p: p[1:] + [0], prices))
print(prefix_check(lambda p: [0] + p[:-1], prices))
```

第一种策略在只有首日数据时输出 0，加入未来价格后首日信号变为 14。第二种返回空列表。每个截断点报告第一个变化，索引从 0 开始。传入按时间升序排列的价格和可信的确定性函数，每期返回一个有限数值。全量前缀重跑适合短样本，线性策略的总计算量为平方级。

CLI 只解析源码，不执行策略。静态命中需要人工判断，预测标签也可能合法使用负周期。变量计算出的窗口、跨文件数据流和外部数据版本可能漏检。动态检查只覆盖给定样本，无法确认收益、交易成本或幸存者偏差。
