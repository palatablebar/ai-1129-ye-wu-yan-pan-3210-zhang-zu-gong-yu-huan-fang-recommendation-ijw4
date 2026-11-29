CODE = '3210'
PROJECT = '长租公寓换房推荐'
ROLE = '公寓运营专员'
UI = False
MODULES = {'swap_ticket': {'label': '换房需求受理',
                 'purpose': '规范化租客、现居单元、互换同意和搬迁区间',
                 'core': 'intake.py'},
 'lease_events': {'label': '租约时点台账',
                  'purpose': '解析当前可知的房屋租约、押金和保留状态',
                  'core': 'state.py'},
 'unit_facets': {'label': '可达房源召回',
                 'purpose': '计算房屋属性和地区相关性，硬过滤双向可入住资格',
                 'core': 'recall.py'},
 'move_chain': {'label': '搬迁交换时间链',
                'purpose': '对齐两份租约、房源交接日与电梯维护时段',
                'core': 'logistics.py'},
 'deposit_reconcile': {'label': '保证金差额核对',
                       'purpose': '计算可携押金、账面补差、重叠租期与互换双方账目',
                       'core': 'settle.py'},
 'relocation_rank': {'label': '换房候选优先级',
                     'purpose': '把适配、等待与现金占用匹配为可执行排序和排除明细',
                     'core': 'priorities.py'}}
