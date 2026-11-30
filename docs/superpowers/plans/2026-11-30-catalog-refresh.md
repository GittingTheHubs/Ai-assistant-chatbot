# Catalog Refresh Implementation Plan

**Goal:** บอทใช้เฉพาะสินค้าที่อยู่บน mon.co.th และราคาตรงกับเว็บ ณ เวลาที่รีเฟรช

**Architecture:** `refresh_catalog.py` รวม `products_enriched.csv` (ไม่แตะ) กับ `products.json` เป็น `products_live.csv` แล้ว `main.py` กับ `vector_v2.py` อ่านไฟล์นั้น `vector_sync.py` embed เฉพาะสินค้าที่เนื้อหาเปลี่ยน

**Spec:** `docs/superpowers/specs/2026-11-30-catalog-refresh-design.md`

## Global Constraints

- ดึงไม่ครบหรือจำนวนลดเกิน 20% ต้องไม่เขียนไฟล์ (`--force` ข้ามได้เฉพาะเรื่องจำนวน)
- ราคาหลอก: สินค้าที่ราคาสูงสุด ≤ 1 บาท (แก้จาก spec เดิม เพราะ Amazon S3 มีราคาจริง 0.5 และ 1 บาทต่อ GB)
- ตัวเลือกราคา 0 ไม่ใช่ราคา
- test ทุกชุดรันได้โดยไม่มี Ollama

## Review Focus

- หน้าแรกว่างหรือ JSON ผิดรูป: หยุด ไม่เขียนไฟล์
- ชื่อซ้ำที่บางตัวไม่มีราคา: ช่วงราคาคิดจากตัวที่มีราคา
- สินค้าที่เคยมีราคาแล้วเว็บเป็น 0: ขึ้น "ติดต่อสอบถาม"
- ราคาต่ำกว่า 1 บาท: ไม่แสดงเป็น "0 THB"
- build vector DB ค้าง: เปิดใหม่แล้วเติมเฉพาะที่ขาด

## Tasks

1. `refresh_catalog.py`: `fetch_live(get, sleep) -> dict`, `build_live(enriched, live) -> (DataFrame, report)`, `save(df, path, force)` และ `test_refresh.py`
2. `vector_sync.py`: `sync(store, documents) -> (embedded, deleted)` และ test ใน `test_refresh.py`
3. ต่อเข้า `main.py`, `vector_v2.py`, `diagnose.py`, `ict68.py` และตัด NetEvid
4. แยกคำถามที่ไม่มีคำตอบ, CI, README, วัดค้นหาซ้ำ, PR
