import asyncio

import gevent.selectors

__all__ = ["EventLoop"]


class EventLoop(asyncio.SelectorEventLoop):
    """
    An asyncio event loop that uses gevent for scheduling and runs in a spawned
    greenlet
    """

    def __init__(self, selector=None):
        super().__init__(selector or gevent.selectors.DefaultSelector())

    def run_forever(self):
        greenlet = gevent.spawn(super(EventLoop, self).run_forever)
        greenlet.join()

    def run_in_executor(self, executor, func, *args):
        """
        Run `func` on gevent's thread pool instead of the default
        `ThreadPoolExecutor`.

        Under gevent monkey patching the default executor's workers are
        greenlets, so a genuinely blocking call (a C extension, CPU-bound
        code) stalls the hub and with it the whole loop. gevent's thread pool
        uses real OS threads even when patched. An explicitly passed executor
        is used as-is.
        """
        if executor is not None:
            return super().run_in_executor(executor, func, *args)

        if self.is_closed():
            raise RuntimeError("Event loop is closed")

        future = self.create_future()
        async_result = gevent.get_hub().threadpool.spawn(func, *args)

        def on_done(async_result):
            # runs in the hub; call_soon_threadsafe also wakes up the loop
            try:
                self.call_soon_threadsafe(_copy_result_to_future, async_result, future)
            except RuntimeError:
                # loop closed before the call finished
                pass

        async_result.rawlink(on_done)
        return future


def _copy_result_to_future(async_result, future):
    if future.cancelled():
        return

    try:
        future.set_result(async_result.get(block=False))
    except Exception as e:
        future.set_exception(e)
