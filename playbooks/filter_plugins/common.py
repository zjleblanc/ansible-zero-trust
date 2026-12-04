# Copyright (c) 2026
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Filters for assembling PQC posture reports from hostvars."""

from __future__ import annotations


def pqc_crypto_reports(hostvars, hostnames):
    """Return ``pqc_crypto_report`` facts for hosts that defined them.

    :param hostvars: Ansible ``hostvars`` magic variable
    :param hostnames: iterable of inventory hostnames (for example ``ansible_play_hosts_all``)
    :returns: list of posture report dicts in hostname order
    """
    reports = []
    for name in hostnames:
        try:
            host = hostvars[name]
        except KeyError:
            continue
        if "pqc_crypto_report" not in host:
            continue
        reports.append(host["pqc_crypto_report"])
    return reports


class FilterModule:
    """Ansible filter plugin entry point."""

    def filters(self):
        return {
            "pqc_crypto_reports": pqc_crypto_reports,
        }
