#!/bin/sh
# make-secure-policy.sh LEARNED CONTRACT_POLICY > secure.secpol
#
# Builds the policy for the secure image from two parts:
#   LEARNED          what secpolgenerate wrote in develop mode: QNX's own
#                    services, and the abilities each QPP process used
#                    (pathspace, public_channel, slogger2, ...)
#   CONTRACT_POLICY  what `blueprint secpol` wrote from blueprint.yaml: the
#                    four types, allow_attach for /dev/signal, and one
#                    `channel connect` rule per edge of the contract
#
# Every route to qpp_t that secpolgenerate learned is taken out of LEARNED,
# so the only ways to reach qpp in the result are the contract's rules.
# That includes the shell's own write to /dev/signal, which the learner saw
# and the contract does not have. Two rules are added by hand: `trace`, as
# in the cockpit demo, because secpolgenerate cannot learn tracing; and
# `gain_priv:channel_connect` for the root shell, because once the shell
# itself may not reach qpp_t, secpolcompile refuses to let it start
# processes (`on -T`) whose types may.
set -e
LEARNED=$1; CONTRACT=$2
TYPES='qpp_t|echo_actuator_t|sample_signal_consumer_t|sample_signal_publisher_t'
sed -E \
  -e "/^type ($TYPES);$/d" \
  -e '/^allow_attach qpp_t \{$/,/^\};$/d' \
  -e '/^    channel_connect:qpp_t$/d' \
  -e 's/^(    channel_connect:.*),qpp_t(,|$)/\1\2/' \
  -e 's/^(    channel_connect:)qpp_t,/\1/' \
  -e "/^type user_root_t;$/r $CONTRACT" \
  "$LEARNED"
cat <<'RULE'

# Added by hand: secpolgenerate cannot learn tracing, so let the root shell trace.
allow user_root_t self:ability {
    trace
};

# Added by hand: the root shell may not connect to qpp_t, but it starts the
# QPP processes with `on -T`, and their types may. Without this secpolcompile
# stops with "cannot be granted ability 'settypeid:echo_actuator_t' as it
# would gain abilities: channel_connect".
allow user_root_t self:ability {
    gain_priv:channel_connect
};
RULE
