"""Evidence-based planning from saved Ford observations, never deployment authority."""
from collections import Counter

REVISION = 1


def assess(inputs, references=()):
    packages=inputs['packages'];counts=Counter(p['kind'] for p in packages)
    storage=[]
    for p in inputs['partitions']:
        total,free=p['total_bytes'],p['available_bytes']
        storage.append({**p,'used_bytes_approximate':total-free,
                        'available_percent_approximate':round(100*free/total,1),
                        'physical_policy_qualified':False,'minimum_free_bytes':None,
                        'recovery_reserve_bytes':None,'installation_allowed':False})
    unknown=['QNX version and build','processor/board identity','target ABI and compiler variant',
             'graphics, touch and notification integration','native diagnostic and trusted vehicle-state interfaces',
             'FMods Installer liveness and Tools version','physical flash capacity and writable mount policy']
    if not inputs['apim']['part_number']:unknown.insert(0,'APIM hardware part number and generation')
    configuration=inputs.get('configuration',{}).get('status','unavailable')
    tasks=[{'id':'use-saved-radio-profile','action':'Run shared production code with the saved partition measurements; keep synthetic operating signals explicit.','owner_action':False},
           {'id':'resolve-unavailable-identification','action':'Review the documented Ford AC/AB information-utility fallback before requesting another pass; no reset or repair is authorized.','owner_action':False},
           {'id':'qualify-homebrew-entry','action':'Use the separate bounded entry test only if QNX and homebrew information is still needed. A missing daemon requires a separate reviewed maintenance operation.','owner_action':True},
           {'id':'obtain-licensed-runtime','action':'Obtain matching legacy ARM QNX SDK/runtime entitlement and board support; vehicle discovery cannot grant a software license.','owner_action':True}]
    return {'schema_version':REVISION,'kind':'saved-radio-assessment','source_sha256':inputs['source_sha256'],
            'reported_radio':inputs['apim'],'reported_system':inputs['system'],
            'package_counts':dict(sorted(counts.items())),'packages':packages,'matching_references':list(references),
            'storage':storage,'storage_observations':inputs.get('partition_observations',[]),
            'shared_mounts':inputs.get('ambiguous_partition_mounts',[]),
            'storage_limits':['Mounted image sizes cannot be summed into physical flash capacity.',
                              'High image utilization does not establish pressure on a writable partition.',
                              'Rounded free space is an observation, not an installation or recovery budget.'],
            'configuration':configuration,'collection_quality':inputs.get('collection_quality',{}),
            'optimization':{'gracenote':'Music identification and media information. Its reported mounted size is not verified recoverable space; removal and restoration remain unqualified.',
                            'navigation':'Nine regional map identifiers do not establish state-level coverage. The smallest licensed New England combination is unverified; no maps were acquired or removed.',
                            'voice':'Installed identifiers are retained. No smaller replacement or safe removal is qualified.'},
            'unknowns':unknown,'next_tasks':tasks,'physical_deployment_allowed':False,
            'factory_settings_retrieved':False,'vehicle_mutation_authorized':False}
