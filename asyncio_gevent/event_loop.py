import asyncio

import gevent.selectors
import gevent.socket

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

    async def getaddrinfo(self, host, port, *, family=0, type=0, proto=0, flags=0):
        return await self._run_in_greenlet(gevent.socket.getaddrinfo, host, port, family, type, proto, flags)

    async def getnameinfo(self, sockaddr, flags=0):
        return await self._run_in_greenlet(gevent.socket.getnameinfo, sockaddr, flags)

    def _run_in_greenlet(self, func, *args):
        """
        Run `func` in a spawned greenlet and return an asyncio future that
        resolves with its result.

        asyncio resolves names on the default thread pool executor. gevent's
        resolver is already cooperative, so a greenlet avoids the thread pool
        and keeps the loop responsive while a lookup is in flight.
        `greenlet_to_future` is not used here because it joins the greenlet
        on the default executor.
        """
        future = self.create_future()

        def on_dead(greenlet):
            # runs in the hub; call_soon_threadsafe also wakes up the loop
            try:
                self.call_soon_threadsafe(_copy_result_to_future, greenlet, future)
            except RuntimeError:
                # loop closed before the greenlet finished
                pass

        greenlet = gevent.spawn(func, *args)
        greenlet.link(on_dead)

        def on_future_done(future):
            if future.cancelled():
                greenlet.kill(block=False)

        future.add_done_callback(on_future_done)

        return future


def _copy_result_to_future(greenlet, future):
    if future.cancelled():
        return

    try:
        result = greenlet.get(block=False)
    except Exception as e:
        future.set_exception(e)
    else:
        if isinstance(result, gevent.GreenletExit):
            future.cancel()
        else:
            future.set_result(result)
