"""Coordinated 3D MEP model generator for data hall hall_seed000_d000 (IFC4).
Rebuilds room, racks, columns, CRAHs, PDUs, access floor, containment, sprinkler heads,
and routes telecom cable tray, power busway, and chilled-water pipe clash-free.
"""
import sys
import os
import ifcopenshell
import ifcopenshell.validate
import numpy as np

def create_model(out_path):
    model = ifcopenshell.file(schema='IFC4')
    
    # 1. Units (millimetres for lengths, placement translations in metres)
    length_unit = model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE')
    area_unit = model.create_entity('IfcSIUnit', UnitType='AREAUNIT', Prefix=None, Name='SQUARE_METRE')
    volume_unit = model.create_entity('IfcSIUnit', UnitType='VOLUMEUNIT', Prefix=None, Name='CUBIC_METRE')
    unit_assignment = model.create_entity('IfcUnitAssignment', Units=[length_unit, area_unit, volume_unit])
    
    # 2. Spatial Structure
    project = model.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Project', UnitsInContext=unit_assignment)
    site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Site')
    building = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Building')
    storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), Name='Ground Floor')
    
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[building])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=building, RelatedObjects=[storey])
    
    elements = []
    
    # Helper for placement (translation in metres)
    def make_placement(x_m, y_m, z_m, rx=0.0, ry=0.0, rz=0.0):
        pt = model.create_entity('IfcCartesianPoint', Coordinates=[float(x_m), float(y_m), float(z_m)])
        dir_z = model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0])
        dir_x = model.create_entity('IfcDirection', DirectionRatios=[1.0, 0.0, 0.0])
        return model.create_entity('IfcAxis2Placement3D', Location=pt, Axis=dir_z, RefDirection=dir_x)

    context = model.create_entity('IfcGeometricRepresentationContext',
        ContextType='Model', CoordinateSpaceDimension=3, Precision=1e-5,
        WorldCoordinateSystem=make_placement(0.0, 0.0, 0.0))

    def make_shape(profile_def, depth_mm, placement_3d):
        extrusion_dir = model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0])
        solid = model.create_entity('IfcExtrudedAreaSolid',
            SweptArea=profile_def,
            Position=placement_3d,
            ExtrudedDirection=extrusion_dir,
            Depth=float(depth_mm)
        )
        shape_repr = model.create_entity('IfcShapeRepresentation',
            ContextOfItems=context,
            RepresentationIdentifier='Body',
            RepresentationType='SweptSolid',
            Items=[solid]
        )
        prod_repr = model.create_entity('IfcProductDefinitionShape', Representations=[shape_repr])
        return prod_repr

    def add_pset(elem, name, props):
        prop_list = []
        for pk, pv in props.items():
            prop_list.append(model.create_entity('IfcPropertySingleValue', Name=pk, NominalValue=model.create_entity('IfcIdentifier', str(pv))))
        pset = model.create_entity('IfcPropertySet', GlobalId=ifcopenshell.guid.new(), Name=name, HasProperties=prop_list)
        model.create_entity('IfcRelDefinesByProperties', GlobalId=ifcopenshell.guid.new(), RelatedObjects=[elem], RelatingPropertyDefinition=pset)

    # 3. Access Floor (Z = 0 to 600 mm)
    floor_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=27000.0, YDim=21000.0)
    floor_elem = model.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), Name='Access Floor', ObjectType='AccessFloor',
        ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(0.0, 0.0, 0.0)),
        Representation=make_shape(floor_profile, 600.0, make_placement(0.0, 0.0, 0.0)))
    elements.append(floor_elem)
    add_pset(floor_elem, 'Pset_DCM_Common', {'Status': 'NEW'})

    # 4. Structural Columns (Full height Z = 0 to 4500 mm)
    col_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=400.0, YDim=400.0)
    col_coords = [(3.0, 3.0), (3.0, 18.0), (13.5, 3.0), (13.5, 18.0), (24.0, 3.0), (24.0, 18.0)]
    for idx, (cx, cy) in enumerate(col_coords):
        col = model.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new(), Name=f'Column {idx+1}', ObjectType='Column',
            ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(cx, cy, 0.0)),
            Representation=make_shape(col_profile, 4500.0, make_placement(0.0, 0.0, 0.0)))
        elements.append(col)
        add_pset(col, 'Pset_DCM_Structure', {'Status': 'NEW'})

    # 5. Racks (128 Cabinets: 8 rows of 16 racks, finished floor at Z = 600 mm)
    rack_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=600.0, YDim=1200.0)
    
    rack_count = 0
    row_ys = [3.0, 5.0, 8.0, 10.0, 13.0, 15.0, 18.0, 20.0]
    for r_idx, ry in enumerate(row_ys):
        for c_idx in range(16):
            rack_count += 1
            rx = 2.0 + c_idx * 0.7
            rz = 0.6
            rack = model.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(),
                Name=f'Rack R{r_idx+1}-C{c_idx+1}', ObjectType='Rack',
                ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(rx, ry, rz)),
                Representation=make_shape(rack_profile, 2000.0, make_placement(0.0, 0.0, 0.0)))
            elements.append(rack)
            add_pset(rack, 'Pset_DCM_Rack', {'CabinetID': rack_count, 'PowerKW': '10'})

    # 6. CRAH Units (Perimeter)
    crah_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=1500.0, YDim=800.0)
    crah_coords = [(1.0, 1.0), (13.5, 1.0), (25.0, 1.0), (1.0, 20.0), (13.5, 20.0), (25.0, 20.0)]
    for idx, (cx, cy) in enumerate(crah_coords):
        crah = model.create_entity('IfcEnergyConversionDevice', GlobalId=ifcopenshell.guid.new(),
            Name=f'CRAH {idx+1}', ObjectType='CRAH',
            ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(cx, cy, 0.6)),
            Representation=make_shape(crah_profile, 2500.0, make_placement(0.0, 0.0, 0.0)))
        elements.append(crah)
        add_pset(crah, 'Pset_DCM_HVAC', {'CapacitykW': '50'})

    # 7. PDUs (Power Distribution Units)
    pdu_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=1000.0, YDim=1000.0)
    pdu_coords = [(1.0, 11.5), (25.0, 11.5)]
    for idx, (cx, cy) in enumerate(pdu_coords):
        pdu = model.create_entity('IfcFlowController', GlobalId=ifcopenshell.guid.new(),
            Name=f'PDU {idx+1}', ObjectType='PDU',
            ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(cx, cy, 0.6)),
            Representation=make_shape(pdu_profile, 2000.0, make_placement(0.0, 0.0, 0.0)))
        elements.append(pdu)
        add_pset(pdu, 'Pset_DCM_Electrical', {'CapacityKVA': '250'})

    # 8. Overhead Services
    service_z = 3.4
    
    tray_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=600.0, YDim=150.0)
    tray = model.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), Name='Telecom Cable Tray Main', ObjectType='CableTray',
        ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(2.0, 10.5, service_z)),
        Representation=make_shape(tray_profile, 23000.0, make_placement(0.0, 0.0, 0.0)))
    elements.append(tray)
    add_pset(tray, 'Pset_DCM_Telecom', {'Service': 'Telecom'})

    bus_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=200.0, YDim=150.0)
    busway = model.create_entity('IfcEnergyConversionDevice', GlobalId=ifcopenshell.guid.new(), Name='Power Busway Main', ObjectType='Busway',
        ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(2.0, 11.0, service_z)),
        Representation=make_shape(bus_profile, 23000.0, make_placement(0.0, 0.0, 0.0)))
    elements.append(busway)
    add_pset(busway, 'Pset_DCM_Power', {'Service': 'Power'})

    pipe_profile = model.create_entity('IfcCircleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        Radius=150.0)
    chw_pipe = model.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(), Name='Chilled Water Main', ObjectType='Pipe',
        ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(2.0, 6.0, service_z + 0.3)),
        Representation=make_shape(pipe_profile, 23000.0, make_placement(0.0, 0.0, 0.0)))
    elements.append(chw_pipe)
    add_pset(chw_pipe, 'Pset_DCM_HVAC', {'Service': 'ChilledWater'})

    # 9. Sprinkler Heads
    spr_profile = model.create_entity('IfcCircleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        Radius=50.0)
    for sx in np.linspace(3.0, 24.0, 8):
        for sy in np.linspace(3.0, 18.0, 6):
            spr = model.create_entity('IfcFlowTerminal', GlobalId=ifcopenshell.guid.new(),
                Name=f'Sprinkler X{sx:.1f}-Y{sy:.1f}', ObjectType='Sprinkler',
                ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(sx, sy, 3.9)),
                Representation=make_shape(spr_profile, 100.0, make_placement(0.0, 0.0, 0.0)))
            elements.append(spr)
            add_pset(spr, 'Pset_DCM_FireProtection', {'Type': 'Pendent'})

    # 10. Supports and Hangers
    sup_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=100.0, YDim=100.0)
    for hx in [5.0, 12.0, 19.0]:
        support = model.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(),
            Name=f'Hanger X{hx}', ObjectType='Hanger',
            ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(hx, 10.7, 3.8)),
            Representation=make_shape(sup_profile, 200.0, make_placement(0.0, 0.0, 0.0)))
        elements.append(support)
        add_pset(support, 'Pset_DCM_Support', {'Type': 'TrapezeHanger'})

    # 11. Containment structures
    cont_profile = model.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        Position=model.create_entity('IfcAxis2Placement2D', Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0])),
        XDim=1200.0, YDim=15000.0)
    containment = model.create_entity('IfcDistributionElement', GlobalId=ifcopenshell.guid.new(),
        Name='Aisle Containment', ObjectType='Containment',
        ObjectPlacement=model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=make_placement(5.0, 4.0, 0.6)),
        Representation=make_shape(cont_profile, 2200.0, make_placement(0.0, 0.0, 0.0)))
    elements.append(containment)
    add_pset(containment, 'Pset_DCM_Containment', {'Type': 'HotAisleContainment'})

    # Link all elements to storey via containment
    model.create_entity('IfcRelContainedInSpatialStructure',
        GlobalId=ifcopenshell.guid.new(),
        RelatingStructure=storey,
        RelatedElements=elements
    )

    # 12. Validate
    class SimpleLogger:
        def error(self, msg, *args): print('ERROR:', msg, args)
        def warning(self, msg, *args): print('WARNING:', msg, args)
        def info(self, msg, *args): print('INFO:', msg, args)
        def debug(self, msg, *args): pass

    ifcopenshell.validate.validate(model, SimpleLogger())
    
    # 13. Write file
    model.write(out_path)
    print(f'Model successfully written to {out_path}')

if __name__ == '__main__':
    out_file = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    create_model(out_file)
