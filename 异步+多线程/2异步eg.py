import aiohttp
import asyncio
import time

async def fetch_url(session, url):
    try:
        async with session.get(url) as response:
            return await response.text()
    except Exception as e:
        print(f"❌ 请求失败：{e}")
        return None

async def main():
    urls = [
        "https://www.example.com",
        "https://httpbin.org/get"
    ]
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_url(session, url) for url in urls]
        results = await asyncio.gather(*tasks)
        for r in results:
            print(r)  # 打印前 100 字符

if __name__ == "__main__":
    t0=time.time()
    asyncio.run(main())
    print(f'用时{(time.time()-t0):.3f}s')
