COAL-FEEDER-01 is the Coal Conveyor and Feeder. It carries coal to the furnace. Limits: temperature should stay at or below 65 °C, and coal flow should stay at or above 180 T/h.

FURNACE-01 is the Boiler Combustion Furnace. It burns coal to make heat. Limits: temperature should stay between 1050 °C and 1250 °C, and pressure should stay at or below 1.2 bar.

BOILER-01 is the Superheated Steam Boiler. It uses heat from the furnace to turn water into steam. Limits: temperature should stay at or below 565 °C, pressure should stay at or below 185 bar, and steam flow should stay at or above 1600 T/h.

CHIMNEY-01 is the Flue Scrubber and Chimney. It cleans the smoke and releases it. Limits: temperature should stay at or below 150 °C, and the NOx reading (stored as flow rate) should stay at or below 200 mg/Nm³.

STEAM-LINE-01 is the Main Steam Header Pipe. It carries steam from the boiler to the turbine. Limits: temperature should stay at or below 560 °C, and pressure should stay at or below 185 bar.

TURBINE-01 is the Multi-Stage Steam Turbine. Steam spins it, and it turns the generator. Limits: temperature should stay at or below 140 °C, and pressure should stay at or below 25 bar. An alarm starts earlier, above 130 °C.

GENERATOR-01 is the Electric Power Generator. It turns the turbine's movement into electricity. Limits: temperature should stay at or below 80 °C, and power (stored as flow rate) should stay at or above 500 MW.

TRANSFORMER-01 is the Step-Up Grid Transformer. It raises the voltage before the power goes to the grid. Limits: temperature should stay at or below 85 °C, and voltage (stored as pressure) should stay at or below 420 kV.

CONDENSER-01 is the Surface Steam Condenser. It cools used steam back into water. Limits: temperature should stay at or below 45 °C, and pressure should stay at or below 0.1 bar. Higher pressure means the vacuum is being lost.

FEEDWATER-01 is the Boiler Feedwater Return. It pumps water back to the boiler. Limits: temperature should stay at or below 300 °C, and pressure should stay at or above 170 bar.

COOLING-WATER-01 is the River Cooling Water Intake. It brings river water to cool the condenser. Limits: temperature should stay at or below 32 °C, and pressure should stay at or below 8 bar.

TRANSMISSION-01 is the 400 kV Transmission Lines. They carry the power to the grid. Limit: voltage (stored as pressure) should stay at or below 420 kV.

The health score goes from 10 to 100. Above 80 is normal, 51 to 80 is a warning, and 50 or less is critical. The score drops when a reading goes outside its limits.
