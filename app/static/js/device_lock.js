// Device Fingerprinting & Lock Script for Smart Attendance System

(function() {
    function getOrCreateDeviceId() {
        let deviceId = localStorage.getItem('smart_attn_device_uuid');
        if (!deviceId) {
            deviceId = 'DEV-' + 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
                const r = Math.random() * 16 | 0, v = c == 'x' ? r : (r & 0x3 | 0x8);
                return v.toString(16);
            });
            localStorage.setItem('smart_attn_device_uuid', deviceId);
        }
        return deviceId;
    }

    function collectDeviceTraits() {
        const traits = {
            user_agent: navigator.userAgent || '',
            screen_res: `${window.screen.width}x${window.screen.height} (depth:${window.screen.colorDepth})`,
            platform: navigator.platform || '',
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || '',
            random_device_id: getOrCreateDeviceId()
        };
        return traits;
    }

    window.getStudentDeviceTraits = collectDeviceTraits;

    document.addEventListener('DOMContentLoaded', function() {
        const loginForm = document.getElementById('loginForm');
        if (loginForm) {
            const deviceDataInput = document.getElementById('device_data');
            if (deviceDataInput) {
                deviceDataInput.value = JSON.stringify(collectDeviceTraits());
            }
            
            loginForm.addEventListener('submit', function() {
                if (deviceDataInput) {
                    deviceDataInput.value = JSON.stringify(collectDeviceTraits());
                }
            });
        }
    });
})();
