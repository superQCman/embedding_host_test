import m5
from m5.objects import Cache

class Kunpeng920L1ICache(Cache):
    """
    鲲鹏920 L1 指令缓存
    实测延迟: 4.38 ns @ 2.6GHz ≈ 11 cycles
    """
    size = "64KiB"
    assoc = 4
    tag_latency = 20
    data_latency = 80
    response_latency = 10
    mshrs = 4
    tgts_per_mshr = 8
    writeback_clean = False

    def connectCPU(self, cpu):
        self.cpu_side = cpu.icache_port

    def connectBus(self, bus):
        self.mem_side = bus.cpu_side_ports


class Kunpeng920L1DCache(Cache):
    """
    鲲鹏920 L1 数据缓存
    实测延迟: 4.38 ns @ 2.6GHz ≈ 11 cycles
    """
    size = "64KiB"
    assoc = 4
    tag_latency = 20
    data_latency = 80
    response_latency = 10
    mshrs = 10
    tgts_per_mshr = 12
    writeback_clean = False

    def connectCPU(self, cpu):
        self.cpu_side = cpu.dcache_port

    def connectBus(self, bus):
        self.mem_side = bus.cpu_side_ports


class Kunpeng920L2Cache(Cache):
    """
    鲲鹏920 L2 缓存
    实测延迟: 9.31 ns @ 2.6GHz ≈ 24 cycles
    """
    size = "512KiB"
    assoc = 8
    tag_latency = 50
    data_latency = 170
    response_latency = 20
    mshrs = 24
    tgts_per_mshr = 16
    writeback_clean = False

    def connectCPUSideBus(self, bus):
        self.cpu_side = bus.mem_side_ports

    def connectMemSideBus(self, bus):
        self.mem_side = bus.cpu_side_ports


class Kunpeng920L3Bank(Cache):
    """
    鲲鹏920 L3 缓存单个 Bank
    实测延迟: 38.09 ns @ 2.6GHz ≈ 99 cycles
    实际硬件: 2×24MB per NUMA node
    模拟配置: 32MiB per bank
    """
    size = "32MiB"
    assoc = 16
    tag_latency = 200
    data_latency = 770
    response_latency = 20
    mshrs = 32
    tgts_per_mshr = 20
    writeback_clean = False
    clusivity = 'mostly_incl'

    def __init__(self):
        super(Kunpeng920L3Bank, self).__init__()
        # 使用自定义标签存储来支持 128B 缓存行
        from m5.objects import BaseSetAssoc, LRURP
        self.tags = BaseSetAssoc(
            size=self.size,
            assoc=self.assoc,
            entry_size=64,  # ← 64 字节缓存行
            replacement_policy=LRURP()
        )
        
    def connectCPUSideBus(self, bus):
        self.cpu_side = bus.mem_side_ports

    def connectMemSideBus(self, bus):
        self.mem_side = bus.cpu_side_ports