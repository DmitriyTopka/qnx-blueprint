#!/bin/sh
# The start script the QPP traces were recorded with (qpp-start.sh, see
# ../README.md), with one change: each process is started with its security
# type from qpp-contract.secpol, `on -T <type>`. Everything else is as it was,
# including the last line, a write to /dev/signal from this shell. The shell
# is not in the contract.
L=/tmp/qpp-logs; mkdir -p $L
on -T qpp_t qpp -c /system/etc/qpp/signal_catalog.json -m /dev/signal >$L/qpp.log 2>&1 &
i=0; while [ ! -e /dev/signal/Vehicle ] && [ $i -lt 100 ]; do sleep 0.05; i=$((i+1)); done
echo "qpp ready after $i polls" >$L/start.log
on -T echo_actuator_t echo-actuator -c /system/etc/qpp/echo-actuator.json -s /dev/signal >$L/echo-actuator.log 2>&1 &
on -T sample_signal_consumer_t sample-signal-consumer -p -m /dev/signal >$L/consumer-poll.log 2>&1 &
on -T sample_signal_publisher_t sample-signal-publisher -m /dev/signal >$L/publisher.log 2>&1 &
sleep 0.5
on -T sample_signal_consumer_t sample-signal-consumer -a -m /dev/signal >$L/consumer-act.log 2>&1 &
sleep 0.1
echo false > "/dev/signal/Vehicle/ADAS/ABS/IsEnabled?control,text" 2>>$L/start.log && echo "control write ok" >>$L/start.log
