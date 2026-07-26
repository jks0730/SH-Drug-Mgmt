# 垃圾文件完整分析报告

> 生成日期：2026-05-28
> 基准分支：main
> 清理分支：cleanup/garbage-files-20260528

---

## 第一类：backend/tests/legacy/ — 整目录删除

**27 个测试文件 + 1 个 README = 28 个源文件**（不含 `__pycache__/`）

| # | 文件 | 替代覆盖 |
|---|------|---------|
| 1 | `test_active_supply.py` | `test_supply_management.py` |
| 2 | `test_address_search.py` | `test_nearby_suppliers.py` |
| 3 | `test_amap.py` | 高德 API 临时调试 |
| 4 | `test_amap_inputtips.py` | 高德 API 临时调试 |
| 5 | `test_api_debugging.py` | 临时调试脚本 |
| 6 | `test_api_status.py` | 临时调试脚本 |
| 7 | `test_auth.py` | **（原始提案遗漏）** 主测试目录有 `test_auth.py` 覆盖 |
| 8 | `test_debug_order.py` | 临时调试脚本 |
| 9 | `test_dev_supplier_order.py` | 供应商订单调试 |
| 10 | `test_dispatch.py` | `test_logistics_status_update.py` |
| 11 | `test_frontend_api_realtime.py` | 前端 API 临时验证 |
| 12 | `test_gps_requirement.py` | GPS 功能临时验证 |
| 13 | `test_integration_after_merge.py` | 合并后临时验证 |
| 14 | `test_login.py` | `test_auth.py` |
| 15 | `test_logistics_orders.py` | `test_order_management.py` |
| 16 | `test_nearby_address_search.py` | `test_nearby_suppliers.py` |
| 17 | `test_nearby_drug_search.py` | `test_nearby_suppliers.py` |
| 18 | `test_order_stock_effect.py` | `test_order_inventory_sync.py` |
| 19 | `test_order_stock_logic.py` | `test_order_inventory_sync.py` |
| 20 | `test_simplified_trace_query.py` | `test_drug_lifecycle_tracing.py` |
| 21 | `test_step_by_step.py` | 临时调试脚本 |
| 22 | `test_supply_auto_status.py` | `test_supply_management.py` |
| 23 | `test_supply_function.py` | `test_supply_management.py` |
| 24 | `test_supply_utils_direct.py` | 临时验证脚本 |
| 25 | `test_trace_location_display.py` | `test_drug_lifecycle_tracing.py` |
| 26 | `test_zero_stock_behavior.py` | 库存测试覆盖 |
| 27 | `README.md` | 遗留目录说明 |

**操作：`rm -rf backend/tests/legacy/`**

---

## 第二类：backend/tests/ 下冗余测试文件

经实际验证，以下 **7 个文件存在**，可删除：

| # | 文件 | 替代覆盖 | 是否存在 |
|---|------|---------|---------|
| 1 | `test_auth_simple.py` | `test_auth.py` | **存在** |
| 2 | `test_basic.py` | `test_app.py` 已覆盖 | **存在** |
| 3 | `test_orders_complete.py` | `test_orders.py` / `test_order_management.py` | **存在** |
| 4 | `test_inventory_warnings.py` | `test_inventory_warning.py`（单数版保留） | **存在** |
| 5 | `test_supply.py` | `test_supply_management.py` | **存在** |
| 6 | `test_order_inventory_sync.py` | `test_inventory_management.py` | **存在** |
| 7 | `test_circulation.py` | `test_circulation_status_flow.py` + `test_circulation_reporting.py` | **存在**（提案遗漏） |

以下 **5 个文件不存在**（原始提案误报）：

| 文件 | 说明 |
|------|------|
| `test_token_info.py` | 不存在 |
| `test_no_tenant_user.py` | 不存在 |
| `test_dev_users.py` | 不存在 |
| `test_current_order.py` | 不存在 |
| `test_amoxicillin.py` | 不存在 |

**注意：** `test_circulation.py` 在原始提案中未被列入，但经检查内容引用已废弃的字段（`action='ship'` 等），与当前 API 不兼容，应一并删除。

**操作：删除上述 7 个文件**

---

## 第三类：backend/scripts/ 下一次性脚本

**实际存在 26 个文件**。原始提案列出 15 个可删除，**漏报 11 个**。

### 建议删除（15 个 — 原始提案正确部分）

| # | 文件 | 说明 |
|---|------|------|
| 1 | `api_test_amoxicillin.py` | 与 test_amoxicillin 对应的 API 测试 |
| 2 | `api_test_current_order.py` | 与 test_current_order 对应的 API 测试 |
| 3 | `api_test_dev_users.py` | 与 test_dev_users 对应的 API 测试 |
| 4 | `api_test_frontend_scenarios.py` | 前端场景临时测试 |
| 5 | `api_test_inventory_warning.py` | 与 test_inventory_warning 重复 |
| 6 | `api_test_no_tenant_user.py` | 与 test_no_tenant_user 重复 |
| 7 | `api_test_order_flow.py` | 订单流程临时测试 |
| 8 | `api_test_supply.py` | 供应测试临时脚本 |
| 9 | `api_test_token_info.py` | 与 test_token_info 重复 |
| 10 | `demo_dispatch.py` | 调度演示脚本 |
| 11 | `testRead.py` | 命名不规范的临时脚本 |
| 12 | `verify_amap_implementation.py` | 高德实现验证（已完成） |
| 13 | `verify_gps_storage.py` | GPS 存储验证（已完成） |
| 14 | `verify_nearby_api.py` | 附近 API 验证（已完成） |
| 15 | `api_test.ps1` | PowerShell 临时测试脚本 |

### 补充删除（11 个 — 原始提案遗漏）

| # | 文件 | 说明 |
|---|------|------|
| 16 | `create_dev_supplier.py` | 开发供应商创建临时脚本 |
| 17 | `check_latest_gps.py` | GPS 数据检查临时脚本 |
| 18 | `quick_check.py` | 快速检查临时脚本 |
| 19 | `see_data.py` | 数据查看临时脚本 |
| 20 | `simple_check.py` | 简单检查临时脚本 |
| 21 | `simulate_order_creation.py` | 订单创建模拟临时脚本 |
| 22 | `test_nearby_api.py` | 附近 API 测试（已被验证脚本覆盖） |
| 23 | `create_dev_users.py` | 开发用户创建（与 tools/ 重复，临时） |
| 24 | `check_db_write.py` | 数据库写入检查（一次性验证） |
| 25 | `check_db_config.py` | 数据库配置检查（一次性验证） |
| 26 | `check_data.py` | 数据检查（一次性验证） |

### 建议保留（仅 README.md）

| 文件 | 说明 |
|------|------|
| `README.md` | 脚本目录说明 |

**注意：** 原始提案建议保留的 `check_db_config.py`、`check_db_write.py`、`check_data.py`、`dump_db.py`、`migrate_db.py`、`init_db.py` 中，前 3 个属于 scripts/ 且仅是一次性检查脚本，`dump_db.py`、`migrate_db.py`、`init_db.py` 实际在 **tools/** 而非 scripts/ 下。

**操作：删除 scripts/ 下全部 26 个文件，保留 README.md（或一并删除）**

---

## 第四类：backend/tools/ 下一次性迁移工具

**实际存在 35 个文件**。

### 建议删除（28 个 — 已完成使命的一次性工具）

| # | 文件 | 说明 |
|---|------|------|
| 1 | `add_location_to_supply_info.py` | 数据迁移（已完成） |
| 2 | `add_supplier_coordinates.py` | 坐标迁移（已完成） |
| 3 | `apply_coordinates_migration.py` | 坐标迁移（已完成） |
| 4 | `assign_orders_to_logistics.py` | 订单分配临时工具 |
| 5 | `batch_update_locations.py` | 批量更新（已完成） |
| 6 | `check_inventory_distribution.py` | 数据分析临时脚本 |
| 7 | `check_login.py` | 登录检查临时脚本 |
| 8 | `check_tenant_ids.py` | 租户 ID 检查临时脚本 |
| 9 | `clean_logistics.py` | 物流清理临时脚本 |
| 10 | `create_dev_users.py` | 开发用户创建（已完成） |
| 11 | `create_logistics_companies.py` | 物流公司创建（已完成） |
| 12 | `create_regulator_users.py` | 监管用户创建（已完成） |
| 13 | `create_supplier_inventory.py` | 供应商库存初始化（已完成） |
| 14 | `create_tenant_users.py` | 租户用户创建（已完成） |
| 15 | `create_warning_test_data.py` | 预警测试数据创建（已完成） |
| 16 | `delete_imported_suppliers.py` | 供应商删除临时工具 |
| 17 | `fix_database_and_create_admin.py` | 数据库修复（已完成） |
| 18 | `generate_circulation_data.py` | 流通数据生成（已完成） |
| 19 | `import_drugs.py` | 药品导入（已被 import_seed_data.py 替代） |
| 20 | `import_inventory_items.py` | 库存导入（已被 import_seed_data.py 替代） |
| 21 | `import_pharmacies_from_json.py` | 药店导入（已被 import_seed_data.py 替代） |
| 22 | `import_suppliers_from_json.py` | 供应商导入（已被 import_seed_data.py 替代） |
| 23 | `restore_supply_info_structure.py` | 供应信息结构恢复（已完成） |
| 24 | `seed_users.py` | 用户种子（已完成） |
| 25 | `update_inventory_tenant_ids.py` | 租户 ID 更新（已完成） |
| 26 | `update_json_ids.py` | JSON ID 更新（已完成） |
| 27 | `update_tenant_coordinates.py` | 租户坐标更新（已完成，提案重复列出） |
| 28 | `create_test_order.py` | 测试订单创建（一次性，可用 pytest fixture 替代） |

### 建议保留（6 个 — 有持续运维价值）

| # | 文件 | 说明 |
|---|------|------|
| 1 | `import_seed_data.py` | 种子数据导入工具 |
| 2 | `init_db.py` | 数据库初始化 |
| 3 | `migrate_db.py` | 数据库迁移 |
| 4 | `read_db.py` | 数据库读取工具 |
| 5 | `dump_db.py` | 数据库备份导出 |
| 6 | `start_inventory_warning.py` | 预警系统启动 |

### 建议删除目录说明

| 文件 | 说明 |
|------|------|
| `README.md` | 工具目录说明（随工具删除而失去意义） |

**操作：删除 28 个文件 + README.md，保留 6 个**

---

## 第五类：backend/docs/ 下已完成使命的文档

**实际存在 14 个文件**（含 2 个子目录）。原始提案列出 9 个，**漏报 5 个文件 + 1 个子目录**。

### 建议删除（12 个）

| # | 文件 | 说明 |
|---|------|------|
| 1 | `API_TEST_PLAN.md` | 测试计划（已完成） |
| 2 | `database_report.html` | 数据库报告临时文件 |
| 3 | `nearby_feature_part1_testing.md` | 附近功能测试文档（已完成） |
| 4 | `nearby_feature_part2_api.md` | 附近功能 API 文档（已完成） |
| 5 | `order-api-test-guide.md` | 订单测试指南（临时） |
| 6 | `Order-Management-API.postman_collection.json` | Postman 集合（可能过时） |
| 7 | `apifox-environment.json` | ApiFox 环境配置（可能过时） |
| 8 | `apifox-local-testing-guide.md` | ApiFox 指南（可能过时） |
| 9 | `test_script.js` | 临时测试脚本 |
| 10 | `postman/dev-environment.postman_environment.json` | **（提案遗漏）** Postman 开发环境配置 |
| 11 | `postman/Supply-Publish-API.postman_collection.json` | **（提案遗漏）** Postman 供应 API 集合 |
| 12 | `docs/README.md` | 文档目录说明（随文档删除而失去意义） |

### 建议保留（2 个）

| # | 文件 | 说明 |
|---|------|------|
| 1 | `DATABASE_MIGRATION_GUIDE.md` | 数据库迁移指南（持续参考价值） |
| 2 | `api/openapi.yaml` | OpenAPI 规范文档（持续维护价值） |

**操作：删除 12 个文件，保留 2 个**

---

## 汇总统计

| 类别 | 可删除数 | 保留数 | 路径 |
|------|---------|-------|------|
| legacy 目录 | 28 | 0 | `backend/tests/legacy/` |
| 冗余测试 | 7 | — | `backend/tests/test_*.py` |
| 临时脚本 | 26 | 1(README) | `backend/scripts/` |
| 迁移工具 | 29 | 6 | `backend/tools/` |
| 临时文档 | 12 | 2 | `backend/docs/` |
| **总计** | **102** | **9** | — |

### 与原始提案对比

| 指标 | 原始提案 | 实际校正后 |
|------|---------|-----------|
| 可删除文件数 | ~84 | **102** |
| 误报（不存在的文件） | — | **5 个** |
| 漏报（存在但未列入） | — | **23 个** |
| 重复条目 | 1 处 | 已修正 |
| legacy 文件数 | 28 | **28**（正确） |

---

## 执行清单

```bash
# 第一类：整目录删除
rm -rf backend/tests/legacy/

# 第二类：冗余测试文件
rm backend/tests/test_auth_simple.py
rm backend/tests/test_basic.py
rm backend/tests/test_orders_complete.py
rm backend/tests/test_inventory_warnings.py
rm backend/tests/test_supply.py
rm backend/tests/test_order_inventory_sync.py
rm backend/tests/test_circulation.py

# 第三类：scripts/ 全部删除（仅 README 也删）
rm backend/scripts/*.py
rm backend/scripts/*.ps1
# README.md 也删除（目录为空无意义）
rm backend/scripts/README.md

# 第四类：tools/ 删除一次性工具（保留 6 个）
# 保留：import_seed_data.py, init_db.py, migrate_db.py, read_db.py, dump_db.py, start_inventory_warning.py
# 删除其余 28 个 + README
rm backend/tools/add_location_to_supply_info.py
rm backend/tools/add_supplier_coordinates.py
rm backend/tools/apply_coordinates_migration.py
rm backend/tools/assign_orders_to_logistics.py
rm backend/tools/batch_update_locations.py
rm backend/tools/check_inventory_distribution.py
rm backend/tools/check_login.py
rm backend/tools/check_tenant_ids.py
rm backend/tools/clean_logistics.py
rm backend/tools/create_dev_users.py
rm backend/tools/create_logistics_companies.py
rm backend/tools/create_regulator_users.py
rm backend/tools/create_supplier_inventory.py
rm backend/tools/create_tenant_users.py
rm backend/tools/create_warning_test_data.py
rm backend/tools/delete_imported_suppliers.py
rm backend/tools/fix_database_and_create_admin.py
rm backend/tools/generate_circulation_data.py
rm backend/tools/import_drugs.py
rm backend/tools/import_inventory_items.py
rm backend/tools/import_pharmacies_from_json.py
rm backend/tools/import_suppliers_from_json.py
rm backend/tools/restore_supply_info_structure.py
rm backend/tools/seed_users.py
rm backend/tools/update_inventory_tenant_ids.py
rm backend/tools/update_json_ids.py
rm backend/tools/update_tenant_coordinates.py
rm backend/tools/create_test_order.py
rm backend/tools/README.md

# 第五类：docs/ 删除临时文档
rm backend/docs/API_TEST_PLAN.md
rm backend/docs/database_report.html
rm backend/docs/nearby_feature_part1_testing.md
rm backend/docs/nearby_feature_part2_api.md
rm backend/docs/order-api-test-guide.md
rm backend/docs/Order-Management-API.postman_collection.json
rm backend/docs/apifox-environment.json
rm backend/docs/apifox-local-testing-guide.md
rm backend/docs/test_script.js
rm backend/docs/postman/dev-environment.postman_environment.json
rm backend/docs/postman/Supply-Publish-API.postman_collection.json
rm backend/docs/README.md
rmdir backend/docs/postman 2>/dev/null || true
```
