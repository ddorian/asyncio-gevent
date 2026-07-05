import gevent.monkey

gevent.monkey.patch_all()

import asyncio  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

import gevent  # noqa: E402

import asyncio_gevent  # noqa: E402

asyncio.set_event_loop_policy(asyncio_gevent.EventLoopPolicy())


# test_asyncio_on_gevent_will_run_in_dummy_thread


def test_asyncio_on_gevent_will_run_in_dummy_thread_with_asyncio_run():
    assert threading.current_thread().name == "MainThread"

    result = asyncio.run(asyncio_on_gevent_will_run_in_dummy_thread_async("Dummy-1"))
    assert result == 42


def test_asyncio_on_gevent_will_run_in_dummy_thread_with_future_to_greenlet():
    assert threading.current_thread().name == "MainThread"

    greenlet = asyncio_gevent.future_to_greenlet(asyncio_on_gevent_will_run_in_dummy_thread_async("Dummy-2"))
    greenlet.start()
    greenlet.join()
    result = greenlet.get()
    assert result == 42


async def asyncio_on_gevent_will_run_in_dummy_thread_async(expected_name):
    assert threading.current_thread().name == expected_name
    return 42


# test_asyncio_on_gevent_supports_nested_async_calls


def test_asyncio_on_gevent_supports_nested_async_calls_with_asyncio_run():
    result = asyncio.run(asyncio_on_gevent_supports_nested_async_calls_1())
    assert result == 42


def test_asyncio_on_gevent_supports_nested_async_calls_with_future_to_greenlet():
    greenlet = asyncio_gevent.future_to_greenlet(asyncio_on_gevent_supports_nested_async_calls_1())
    greenlet.start()
    greenlet.join()
    result = greenlet.get()
    assert result == 42


async def asyncio_on_gevent_supports_nested_async_calls_1():
    result = await asyncio_on_gevent_supports_nested_async_calls_2()
    assert result == 100
    return 42


async def asyncio_on_gevent_supports_nested_async_calls_2():
    result = await asyncio_on_gevent_supports_nested_async_calls_3()
    assert result == "it works"
    return 100


async def asyncio_on_gevent_supports_nested_async_calls_3():
    await asyncio.sleep(1)
    return "it works"


# test asyncio_on_gevent_supports_awaiting_greenlets


def test_asyncio_on_gevent_supports_awaiting_greenlets_with_asyncio_run():
    asyncio.run(asyncio_on_gevent_supports_awaiting_greenlets_1())


def test_asyncio_on_gevent_supports_awaiting_greenlets_with_future_to_greenlet():
    greenlet = asyncio_gevent.future_to_greenlet(asyncio_on_gevent_supports_awaiting_greenlets_1())
    greenlet.start()
    greenlet.join()
    result = greenlet.get()
    assert result is None


async def asyncio_on_gevent_supports_awaiting_greenlets_1():
    current_thread = threading.current_thread()
    result = await asyncio_gevent.greenlet_to_future(
        gevent.spawn(asyncio_on_gevent_supports_awaiting_greenlets_2, current_thread)
    )
    assert result == 42


def asyncio_on_gevent_supports_awaiting_greenlets_2(parent_thread):
    assert threading.current_thread() != parent_thread

    time.sleep(1)

    return 42


# test_asyncio_on_gevent_resolves_names_with_the_gevent_resolver


def test_asyncio_on_gevent_resolves_names_with_the_gevent_resolver():
    result = asyncio.run(asyncio_on_gevent_resolves_names_with_the_gevent_resolver_async())
    expected = socket.getaddrinfo("localhost", 80, family=socket.AF_INET, type=socket.SOCK_STREAM)
    assert result == expected


async def asyncio_on_gevent_resolves_names_with_the_gevent_resolver_async():
    loop = asyncio.get_running_loop()

    # Name resolution must not go through the default thread pool executor
    def fail(*args, **kwargs):
        raise AssertionError("getaddrinfo must not use run_in_executor")

    loop.run_in_executor = fail  # type: ignore

    return await loop.getaddrinfo("localhost", 80, family=socket.AF_INET, type=socket.SOCK_STREAM)


# test_asyncio_on_gevent_resolves_nameinfo_with_the_gevent_resolver


def test_asyncio_on_gevent_resolves_nameinfo_with_the_gevent_resolver():
    result = asyncio.run(asyncio_on_gevent_resolves_nameinfo_with_the_gevent_resolver_async())
    expected = socket.getnameinfo(("127.0.0.1", 80), 0)
    assert result == expected


async def asyncio_on_gevent_resolves_nameinfo_with_the_gevent_resolver_async():
    loop = asyncio.get_running_loop()

    def fail(*args, **kwargs):
        raise AssertionError("getnameinfo must not use run_in_executor")

    loop.run_in_executor = fail  # type: ignore

    return await loop.getnameinfo(("127.0.0.1", 80), 0)
