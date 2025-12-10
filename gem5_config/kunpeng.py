import m5
from m5.objects import *
import math
import argparse
import sys
import os

# 添加缓存配置路径
sys.path.append(os.path.dirname(__file__))
from caches_kunpeng import *

# ==================== 鲲鹏920 架构参数 ====================
class Kunpeng920Config:
    """
    HiSilicon Kunpeng-920 处理器配置
    - 4 物理 Sockets (物理CPU芯片)
    - 每个 Socket 包含 2 个 NUMA 节点
    - 8 NUMA nodes 总计
    - 每个 Socket 48 Cores = 192 Cores 总计
    - 每个 NUMA 节点 24 Cores
    """
    # 物理拓扑
    num_sockets = 4              # 4个物理CPU插槽
    numa_per_socket = 2          # 每个Socket 2个NUMA节点
    numa_nodes = 8               # 总共8个NUMA节点
    cores_per_socket = 48        # 每个Socket 48核心
    cores_per_numa = 24          # 每个NUMA节点 24核心
    total_cores = 192
    
    # 内存配置
    memory_per_socket = "192GB"  # 每个Socket 384GB（真实硬件是384GB，这里简化为192GB）
    memory_per_numa = "96GB"    # 每个NUMA节点 192GB（真实硬件是192GB，这里简化为96GB）
    channels_per_socket = 8      # 每个Socket 8个内存通道
    channels_per_numa = 4        # 每个NUMA节点 4个内存通道 (真实硬件是6通道，这里简化为4)
    
    # 频率
    base_frequency = "2.6GHz"
    boost_frequency = "3.0GHz"
    
    # 缓存配置
    l1d_size = "64kB"
    l1d_assoc = 4
    l1i_size = "64kB"
    l1i_assoc = 4
    l2_size = "512kB"
    l2_assoc = 8
    l3_size = "24MB"    # 每个NUMA节点 24MB L3
    l3_assoc = 16
    
    # NUMA 距离矩阵
    # 节点 0,1 在 Socket 0
    # 节点 2,3 在 Socket 1
    # 节点 4,5 在 Socket 2
    # 节点 6,7 在 Socket 3
    numa_distances = [
        [10, 11, 24, 25, 24, 25, 24, 25],  # node 0 (Socket 0)
        [11, 10, 25, 24, 25, 24, 25, 24],  # node 1 (Socket 0)
        [24, 25, 10, 11, 24, 25, 24, 25],  # node 2 (Socket 1)
        [25, 24, 11, 10, 25, 24, 25, 24],  # node 3 (Socket 1)
        [24, 25, 24, 25, 10, 11, 24, 25],  # node 4 (Socket 2)
        [25, 24, 25, 24, 11, 10, 25, 24],  # node 5 (Socket 2)
        [24, 25, 24, 25, 24, 25, 10, 11],  # node 6 (Socket 3)
        [25, 24, 25, 24, 25, 24, 11, 10],  # node 7 (Socket 3)
    ]

# ==================== 参数解析 ====================
parser = argparse.ArgumentParser(description='Kunpeng-920 Tiling Benchmark')
parser.add_argument('--binary', type=str, required=True,
                    help='Path to tiling benchmark binary')
parser.add_argument('--num-cpus', type=int, default=1,
                    help='Number of CPU cores to simulate (1-192)')
parser.add_argument('--cpu-type', type=str, default='O3CPU',
                    choices=['O3CPU', 'TimingSimpleCPU', 'AtomicSimpleCPU'])
parser.add_argument('--cpu-clock', type=str, 
                    default=Kunpeng920Config.base_frequency)
parser.add_argument('--ai-cores', type=int, default=32,
                    help='AI Core count for benchmark')
parser.add_argument('--ub-size', type=int, default=256,
                    help='UB size in KB for benchmark')
parser.add_argument('--mem-size', type=str, default='1024GB',
                    help='Total memory size')
parser.add_argument('--config-file', type=str, default='embeddingbag_configs.bin',
                    help='Pre-parsed binary config file')

args = parser.parse_args()

# ==================== 系统配置 ====================
system = System()

system.cache_line_size = 64  # 64 字节
system.clk_domain = SrcClockDomain()
system.clk_domain.clock = args.cpu_clock
system.clk_domain.voltage_domain = VoltageDomain()

system.mem_mode = "timing"
system.mem_ranges = [AddrRange(args.mem_size)]

# ==================== 创建 CPU ====================
print(f"Creating {args.num_cpus} CPU(s) with type {args.cpu_type}")

if args.cpu_type == 'O3CPU':
    CPUClass = ArmO3CPU
    cpu_config = {
        'fetchWidth': 4,
        'decodeWidth': 4,
        'renameWidth': 4,
        'issueWidth': 4,
        'commitWidth': 4,
        'numROBEntries': 128,
        'numPhysIntRegs': 180,
        'numPhysFloatRegs': 180,
        'LQEntries': 48,
        'SQEntries': 32,
        'numIQEntries': 60,
    }
elif args.cpu_type == 'TimingSimpleCPU':
    CPUClass = TimingSimpleCPU
    cpu_config = {}
else:
    CPUClass = AtomicSimpleCPU
    cpu_config = {}

# 创建单核或多核
if args.num_cpus == 1:
    system.cpu = CPUClass(**cpu_config)
    system.cpu.cpu_id = 0
    system.cpu.socket_id = 0
    # system.cpu.numa_node_id = 0
    cpus = [system.cpu]
else:
    system.cpu = [CPUClass(**cpu_config) for i in range(args.num_cpus)]
    for i, cpu in enumerate(system.cpu):
        cpu.cpu_id = i
        # 计算所属的 NUMA 节点和 Socket
        numa_node = i // Kunpeng920Config.cores_per_numa
        socket_id = numa_node // Kunpeng920Config.numa_per_socket
        
        cpu.socket_id = socket_id
        # gem5 中可以用这个标记 NUMA 节点（如果支持）
        # if hasattr(cpu, 'numa_node_id'):
        #     cpu.numa_node_id = numa_node
    cpus = system.cpu

# 打印 CPU 拓扑
if args.num_cpus > 1:
    print("\nCPU Topology:")
    for socket in range(Kunpeng920Config.num_sockets):
        if socket * Kunpeng920Config.cores_per_socket >= args.num_cpus:
            break
        print(f"  Socket {socket}:")
        for numa_local in range(Kunpeng920Config.numa_per_socket):
            numa_global = socket * Kunpeng920Config.numa_per_socket + numa_local
            start_cpu = numa_global * Kunpeng920Config.cores_per_numa
            end_cpu = min(start_cpu + Kunpeng920Config.cores_per_numa - 1, args.num_cpus - 1)
            if start_cpu < args.num_cpus:
                print(f"    NUMA {numa_global}: CPUs {start_cpu}-{end_cpu}")

# ==================== 缓存配置 (参考官方案例) ====================
def create_cache_hierarchy(cpu):
    """为每个 CPU 创建三级缓存"""
    # L1 指令和数据缓存
    cpu.icache = Kunpeng920L1ICache()
    cpu.dcache = Kunpeng920L1DCache()
    
    # 连接到 CPU
    cpu.icache.connectCPU(cpu)
    cpu.dcache.connectCPU(cpu)
    
    # L2 缓存和总线
    cpu.l2bus = L2XBar(width=64, snoop_filter=SnoopFilter(lookup_latency=1))
    cpu.icache.connectBus(cpu.l2bus)
    cpu.dcache.connectBus(cpu.l2bus)
    
    # L2 缓存
    cpu.l2cache = Kunpeng920L2Cache()
    cpu.l2cache.connectCPUSideBus(cpu.l2bus)

# 为所有 CPU 创建缓存
for cpu in cpus:
    create_cache_hierarchy(cpu)

# ==================== L3 缓存和系统总线 ====================
# L3 总线 - 连接所有 CPU 的 L2
system.l3bus = L2XBar(width=64, snoop_filter=SnoopFilter(lookup_latency=1))
for cpu in cpus:
    cpu.l2cache.connectMemSideBus(system.l3bus)

# 创建两个 L3 bank
system.l3cache_bank0 = Kunpeng920L3Bank()
system.l3cache_bank1 = Kunpeng920L3Bank()

# 设置地址交错 (基于 64B 缓存行)
# 使用第6位做交错 (log2(64) = 6)
system.l3cache_bank0.addr_ranges = [AddrRange(
    start=system.mem_ranges[0].start,
    size=system.mem_ranges[0].size(),
    intlvHighBit=6,  # ← 64字节 = 2^6
    intlvBits=1,
    intlvMatch=0
)]

system.l3cache_bank1.addr_ranges = [AddrRange(
    start=system.mem_ranges[0].start,
    size=system.mem_ranges[0].size(),
    intlvHighBit=6,  # ← 64字节 = 2^6
    intlvBits=1,
    intlvMatch=1
)]

# 两个 bank 都连接到 L3 总线
system.l3cache_bank0.connectCPUSideBus(system.l3bus)
system.l3cache_bank1.connectCPUSideBus(system.l3bus)

# 系统内存总线
system.membus = SystemXBar(width=64)
system.l3cache_bank0.connectMemSideBus(system.membus)
system.l3cache_bank1.connectMemSideBus(system.membus)

# ==================== 中断控制器 ====================
for cpu in cpus:
    cpu.createInterruptController()

# ==================== NUMA 内存配置 ====================
class DDR4_Kunpeng(DDR4_2400_8x8):
    """鲲鹏920 DDR4-2933 配置"""
    device_size = '2048MB'
    
    # DDR4-2933 时序
    tCK = '0.682ns'
    tRCD = '13.64ns'
    tCL = '13.64ns'
    tRP = '13.64ns'
    tRAS = '32ns'
    tRFC = '350ns'
    tREFI = '7.8us'
    
    ranks_per_channel = 2
    
    # 带宽优化
    read_buffer_size = 64
    write_buffer_size = 64
    page_policy = 'open_adaptive'


# NUMA 内存配置
num_numa_nodes = Kunpeng920Config.numa_nodes
channels_per_numa = Kunpeng920Config.channels_per_numa
total_channels = num_numa_nodes * channels_per_numa

# 计算每个 NUMA 节点的内存大小
total_mem = system.mem_ranges[0].size()
mem_per_numa = total_mem // num_numa_nodes

print(f"\n{'='*70}")
print(f"NUMA Memory Configuration:")
print(f"  Physical Sockets: {Kunpeng920Config.num_sockets}")
print(f"  NUMA Nodes per Socket: {Kunpeng920Config.numa_per_socket}")
print(f"  Total NUMA Nodes: {num_numa_nodes}")
print(f"  Memory per NUMA: {mem_per_numa / (1024**3):.1f} GB")
print(f"  Channels per NUMA: {channels_per_numa}")
print(f"  Total Memory Channels: {total_channels}")
print(f"{'='*70}\n")

# 创建内存控制器
mem_ctrl_list = []  # 使用临时列表

for numa_id in range(num_numa_nodes):
    socket_id = numa_id // Kunpeng920Config.numa_per_socket
    numa_in_socket = numa_id % Kunpeng920Config.numa_per_socket
    
    # 计算这个 NUMA 节点的地址范围
    numa_start = system.mem_ranges[0].start + numa_id * mem_per_numa
    numa_end = numa_start + mem_per_numa - 1
    
    print(f"Socket {socket_id}, NUMA {numa_id} (local NUMA {numa_in_socket}):")
    print(f"  Address Range: 0x{numa_start:x} - 0x{numa_end:x}")
    print(f"  Size: {mem_per_numa / (1024**3):.1f} GB")
    
    # 为每个 NUMA 节点创建多个内存通道
    for ch in range(channels_per_numa):
        ctrl = MemCtrl()
        ctrl.dram = DDR4_Kunpeng()
        
        # 通道内交错
        ctrl.dram.range = AddrRange(
            start=numa_start,
            size=mem_per_numa,
            intlvHighBit=8,
            intlvBits=2,  # log2(4) = 2
            intlvMatch=ch
        )
        
        ctrl.port = system.membus.mem_side_ports
        
        # 使用动态属性名添加到 system
        ctrl_name = f'mem_ctrl_numa{numa_id}_ch{ch}'
        setattr(system, ctrl_name, ctrl)
        mem_ctrl_list.append(ctrl)
        
        print(f"    Channel {ch}: {ctrl_name}")
    
    print()

print(f"Total Memory Controllers: {len(mem_ctrl_list)}")
print(f"{'='*70}\n")

# ==================== 工作负载配置 ====================
system.workload = SEWorkload.init_compatible(args.binary)

process = Process()
process.cmd = [args.binary, args.config_file]

if args.num_cpus == 1:
    system.cpu.workload = process
    system.cpu.createThreads()
else:
    # 所有 CPU 共享同一个 process（支持多线程）
    for cpu in system.cpu:
        cpu.workload = process
    
    # 只在主 CPU 上创建线程，gem5 会自动处理线程迁移
    for cpu in system.cpu:
        cpu.createThreads()

print(f"\nWorkload assigned to {args.num_cpus} CPU(s)")

# ==================== 启动仿真 ====================
root = Root(full_system=False, system=system)
m5.instantiate()

print("=" * 70)
print("Kunpeng-920 Tiling Benchmark Simulation")
print("=" * 70)
print(f"CPU Configuration:")
print(f"  Type: {args.cpu_type}")
print(f"  Count: {args.num_cpus} cores")
print(f"  Clock: {args.cpu_clock}")
print(f"\nCache Configuration:")
print(f"  L1I: 64KiB × {args.num_cpus} (4-way)")
print(f"  L1D: 64KiB × {args.num_cpus} (4-way)")
print(f"  L2:  512KiB × {args.num_cpus} (8-way)")
print(f"  L3:  48MiB × {Kunpeng920Config.numa_nodes} (16-way)")
print(f"\nMemory:")
print(f"  Size: {args.mem_size}")
print(f"  Type: DDR4-2400")
print(f"\nBenchmark Parameters:")
print(f"  AI Cores: {args.ai_cores}")
print(f"  UB Size: {args.ub_size} KB")
print(f"  Binary: {args.binary}")
print("=" * 70)

print("\nStarting simulation...")
exit_event = m5.simulate()

print("=" * 70)
print("Simulation Complete!")
print(f"Exit @ tick {m5.curTick()} because {exit_event.getCause()}")
print(f"Simulated time: {m5.curTick() / 1e12:.6f} seconds")
print("=" * 70)