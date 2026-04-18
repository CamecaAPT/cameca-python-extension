from cameca_apt.extension.instances import bind_host

from cameca_apt.extension_dev._dev_host import DevHost


def use_dev_host() -> None:
    dev = DevHost()
    bind_host(dev)
