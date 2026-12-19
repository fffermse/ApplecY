"""Non-privileged task sampling for Averon. A row is identified by PID and start tick."""
from pathlib import Path
import os
import signal
from time import monotonic

HZ=os.sysconf("SC_CLK_TCK")
PAGE=os.sysconf("SC_PAGE_SIZE")
PROTECTED={"labwc","systemd","pipewire","pipewire-pulse","wireplumber","dbus-daemon","dbus-broker",
           "waybar","swaybg","mako","lightdm","lxpolkit","applecy-status","applecy-session",
           "desktop-shortcuts","preferences","setup-wizard","register-account","applecy-power","averon-tasks"}


def process(pid):
    folder=Path('/proc')/str(pid)
    raw=(folder/'stat').read_bytes().decode(errors='replace')
    comm,_,fields=raw.rpartition(')')
    name=comm.split('(',1)[1]
    fields=fields.split()
    if name.startswith('python'):
        args=(folder/'cmdline').read_bytes().split(b'\0')
        if len(args)>1 and args[1].startswith(b'/usr/local/lib/applecy/'):
            name=os.fsdecode(args[1]).split('/')[-1]
    key=(pid,int(fields[19]))
    allowed=(pid>1 and pid!=os.getpid() and folder.stat().st_uid==os.getuid() and
             name not in PROTECTED and fields[0] not in ('Z','X') and not name.startswith('dbus-'))
    return key,name,int(fields[11])+int(fields[12]),max(0,int(fields[21]))*PAGE,allowed


def terminate(key):
    # Pin the original process before checking the cached identity to avoid PID reuse.
    fd=os.pidfd_open(key[0])
    try:
        current,_,_,_,allowed=process(key[0])
        if not allowed or current!=key:
            raise PermissionError()
        signal.pidfd_send_signal(fd,signal.SIGTERM)
    finally:
        os.close(fd)


class Monitor:
    def __init__(self):
        self.prev={}
        self.last=None

    def read(self):
        now=monotonic()
        cpu=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
        total,idle=sum(cpu),cpu[3]+cpu[4]
        usage=0.
        elapsed=1
        if self.last:
            before,rest,when=self.last
            usage=max(0,min(100,100-100*(idle-rest)/max(1,total-before)))
            elapsed=max(.01,now-when)
        self.last=total,idle,now
        mem={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
        tasks=[]
        ticks={}
        for path in Path('/proc').iterdir():
            if not path.name.isdigit():
                continue
            try:
                key,name,value,rss,allowed=process(int(path.name))
            except (OSError,ValueError,IndexError):
                continue
            ticks[key]=value
            pct=(value-self.prev.get(key,value))*100/(HZ*elapsed*(os.cpu_count() or 1))
            if name.startswith("applecy-"):
                name="Averon · "+name[8:].replace("-", " ").title()
            tasks.append((key,name,max(0.,min(100.,pct)),rss,allowed))
        self.prev=ticks
        return usage,mem['MemTotal']-mem['MemAvailable'],mem['MemTotal'],tasks
