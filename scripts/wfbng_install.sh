#!/usr/bin/env bash
set -euo pipefail

########################################
# 0. Logging setup
########################################

LOG_FILE="/var/log/wfbng_install.log"
mkdir -p "$(dirname "$LOG_FILE")"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "==== WFB-NG install run at $(date) ===="
echo

echo "========================================================="
echo "        WFB-NG Source Installer (Drone / GS / Relay)"
echo "                    (Raspberry Pi 5)"
echo "========================================================="
echo

##############################
# 1. Ensure running as root
##############################

if [[ $EUID -ne 0 ]]; then
  echo "ERROR: Please run with sudo:"
  echo "  sudo $0"
  exit 1
fi

###############################################################
# 2. DETECT REAL USER AND HOME DIRECTORY
###############################################################

if [[ -n "${SUDO_USER:-}" && "${SUDO_USER}" != "root" ]]; then
    REAL_USER="${SUDO_USER}"
else
    REAL_USER="$(whoami)"
fi

REAL_HOME="$(getent passwd "${REAL_USER}" | cut -d: -f6 || true)"
if [[ -z "${REAL_HOME}" ]]; then
    REAL_HOME="${HOME}"
fi

REPO_DIR="${REAL_HOME}/wfb-ng"

echo "Detected system user     : ${REAL_USER}"
echo "Home directory           : ${REAL_HOME}"
echo "WFB-NG repository path   : ${REPO_DIR}"
echo

#########################
# 3. Ask for device role
#########################

echo "Select device role:"
echo "  1) Ground Station (GS)"
echo "  2) Drone"
echo "  3) None (just build & install, no auto-provision)"
echo

read -rp "Enter option (1/2/3): " ROLE_INPUT

case "$ROLE_INPUT" in
  1) ROLE="gs" ;;
  2) ROLE="drone" ;;
  3) ROLE="none" ;;
  *) echo "Invalid choice. Exiting."; exit 1 ;;
esac

echo
echo "Selected role: ${ROLE}"
echo
sleep 1

#####################################
# 4. Backup existing config / keys
#####################################

BACKUP_DIR="/root/wfb-backup-$(date +%Y%m%d-%H%M%S)"
echo "==> Backing up existing WFB-NG config to ${BACKUP_DIR}"
mkdir -p "${BACKUP_DIR}"

cp -av /etc/wifibroadcast*         "${BACKUP_DIR}/" 2>/dev/null || true
cp -av /etc/*.key                  "${BACKUP_DIR}/" 2>/dev/null || true
cp -av /etc/*.yaml                 "${BACKUP_DIR}/" 2>/dev/null || true
cp -av /etc/default/wifibroadcast  "${BACKUP_DIR}/" 2>/dev/null || true

echo "Config backup complete."
echo

###############################################################
# 5. CHECK FOR OLD WFB-NG INSTALLATION (and stop services)
###############################################################

echo "==> Checking for existing WFB-NG packages and services..."

echo "==> Stopping old WFB-NG services (if running)..."
for svc in wfb-ng wfb-ng-gs wfb-ng-drone wfb-ng-osd wfb-ng-stats wfb-ng-link; do
    if systemctl list-units --type=service --all | grep -q "${svc}.service"; then
        echo " - Stopping ${svc}.service"
        systemctl stop "${svc}.service" 2>/dev/null || true
        systemctl disable "${svc}.service" 2>/dev/null || true
    fi
done
echo "Old WFB-NG services stopped (if they were running)."
echo

OLD_WFB=$(dpkg -l | grep 'wfb-ng' || true)

if [[ -n "$OLD_WFB" ]]; then
    echo "---------------------------------------------------------"
    echo " OLD WFB-NG PACKAGES DETECTED:"
    echo
    dpkg -l | grep 'wfb-ng' || true
    echo
    echo " You can remove the old WFB-NG packages, or keep them and"
    echo " let the new .deb upgrade them in-place."
    echo " NOTE: This script will ONLY ever remove wfb-ng and wfb-ng-osd."
    echo "       It will NOT run 'autoremove'."
    echo "---------------------------------------------------------"
    echo
    read -rp "Do you want to remove old WFB-NG packages (wfb-ng, wfb-ng-osd) only? (y/n): " REMOVE_OLD

    if [[ "$REMOVE_OLD" == "y" || "$REMOVE_OLD" == "Y" ]]; then
        echo "==> Removing old WFB-NG packages (wfb-ng, wfb-ng-osd only)..."
        apt-get remove -y wfb-ng wfb-ng-osd 2>/dev/null || true
        echo "Old WFB-NG packages removed. No autoremove performed."
    else
        echo "Proceeding WITHOUT removing old WFB-NG packages."
        echo "They will be upgraded by the new .deb installation."
        echo
    fi
else
    echo "No previous WFB-NG .deb packages found."
fi

echo

##########################################
# 6. Install build & runtime deps (Pi 5)
##########################################

echo "==> Installing dependencies (Raspberry Pi 5)..."

apt-get update -y

apt-get install -y \
  git build-essential pkg-config \
  libpcap-dev libsodium-dev libevent-dev \
  debhelper devscripts dh-python fakeroot \
  python3-all-dev python3-pyroute2 python3-future \
  python3-msgpack python3-setuptools python3-virtualenv \
  socat iw

apt-get install -y \
  libgstreamer1.0-dev libgstrtspserver-1.0-dev \
  gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
  gstreamer1.0-plugins-bad gstreamer1.0-plugins-ugly \
  gstreamer1.0-tools gstreamer1.0-libav

echo
echo "Dependencies installed."
echo

###############################################################
# 7. BACKUP EXISTING ~/wfb-ng IF PRESENT
###############################################################

REPO_BACKUP=""
if [[ -d "${REPO_DIR}" ]]; then
    TS="$(date +%Y%m%d-%H%M%S)"
    REPO_BACKUP="${REPO_DIR}-backup-${TS}"

    echo "==> Existing wfb-ng folder detected:"
    echo "    ${REPO_DIR}"
    echo "==> Backing it up to:"
    echo "    ${REPO_BACKUP}"
    mv "${REPO_DIR}" "${REPO_BACKUP}"
    echo "Old repository backup complete."
    echo
fi

###############################################################
# 8. Network check before git clone
###############################################################

echo "==> Checking network connectivity to github.com..."
if ! ping -c1 -W3 github.com >/dev/null 2>&1; then
    echo "ERROR: Cannot reach github.com. Check internet and try again."
    exit 1
fi
echo "Network OK."
echo

###############################################################
# 9. Clone fresh full wfb-ng git (all history + tags/releases)
###############################################################

echo "==> Cloning fresh wfb-ng repository into ${REPO_DIR} as ${REAL_USER}..."

sudo -u "${REAL_USER}" -H git clone https://github.com/svpcom/wfb-ng.git "${REPO_DIR}"

cd "${REPO_DIR}"
sudo -u "${REAL_USER}" -H git fetch --all --tags --prune

echo
echo "==> Recent tags (top 10):"
sudo -u "${REAL_USER}" -H git tag --sort=-creatordate | head -n 10 || true
echo

DEFAULT_TAG="wfb-ng-25.01"

read -rp "Enter tag/branch to checkout [default: ${DEFAULT_TAG}]: " WFB_TAG_INPUT
WFB_TAG="${WFB_TAG_INPUT:-$DEFAULT_TAG}"

echo
echo "==> Checking out: ${WFB_TAG}"
sudo -u "${REAL_USER}" -H git checkout "${WFB_TAG}"

echo
sudo -u "${REAL_USER}" -H git status -sb
echo

###############################################################
# 10. Build .deb packages from source
###############################################################

echo "==> Building .deb packages..."
cd "${REPO_DIR}"

make clean || true

if ! make deb; then
  echo "ERROR: 'make deb' failed. See build log in: ${LOG_FILE}"
  exit 1
fi

DEB_DIR="${REPO_DIR}/deb_dist"
DEBS=$(ls "${DEB_DIR}"/wfb-ng*.deb 2>/dev/null || true)

if [[ -z "${DEBS}" ]]; then
  echo "ERROR: No wfb-ng .deb files found in ${DEB_DIR}"
  exit 1
fi

echo
echo "Built .deb packages:"
echo "${DEBS}"
echo

###############################################################
# 11. Install the built packages
###############################################################

echo "==> Installing wfb-ng .deb packages..."
cd "${DEB_DIR}"
dpkg -i wfb-ng*.deb || apt-get install -f -y

echo
echo "WFB-NG installation complete."
echo

###############################################################
# 12. Run init_gs.sh / init_drone.sh if requested
###############################################################

if [[ "${ROLE}" == "gs" ]]; then
  echo "==> Initializing as Ground Station (init_gs.sh)..."
  if command -v init_gs.sh >/dev/null 2>&1; then
    init_gs.sh
  elif [[ -x /usr/sbin/init_gs.sh ]]; then
    /usr/sbin/init_gs.sh
  elif [[ -x /usr/local/sbin/init_gs.sh ]]; then
    /usr/local/sbin/init_gs.sh
  else
    echo "WARNING: init_gs.sh not found. You may need to locate & run it manually."
  fi

elif [[ "${ROLE}" == "drone" ]]; then
  echo "==> Initializing as Drone (init_drone.sh)..."
  if command -v init_drone.sh >/dev/null 2>&1; then
    init_drone.sh
  elif [[ -x /usr/sbin/init_drone.sh ]]; then
    /usr/sbin/init_drone.sh
  elif [[ -x /usr/local/sbin/init_drone.sh ]]; then
    /usr/local/sbin/init_drone.sh
  else
    echo "WARNING: init_drone.sh not found. You may need to locate & run it manually."
  fi

else
  echo "ROLE=none → Skipping auto-provision (no init_* script called)."
fi

echo
echo "========================================================="
echo "   DONE. WFB-NG (${WFB_TAG}) built and installed."
echo "---------------------------------------------------------"
echo "  Role               : ${ROLE}"
echo "  Chosen tag/branch  : ${WFB_TAG}"
echo "  Repo path          : ${REPO_DIR}"
echo "  Config backup path : ${BACKUP_DIR}"
if [[ -n "${REPO_BACKUP}" ]]; then
  echo "  Old repo backup    : ${REPO_BACKUP}"
fi
echo "  Log file           : ${LOG_FILE}"
echo "========================================================="
echo
