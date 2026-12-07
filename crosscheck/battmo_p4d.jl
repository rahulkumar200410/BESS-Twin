using BattMo, Jutul, JSON, Statistics
cp_ = load_cell_parameters(; from_file_path = "chen_thermal.json")
ms = load_model_settings(; from_default_set = "p4d_cylindrical")
ss = load_simulation_settings(; from_default_set = "p4d_cylindrical")
ms["ThermalModel"] = "Decoupled"
ss["AngularGridPoints"] = 8
cp_["Cell"]["SurfaceHeatTransferCoefficient"] = parse(Float64, get(ENV,"HTC","300"))
k = parse(Float64, get(ENV,"KSCALE","0.3"))
ts=Float64[0.0]; Is=Float64[50.0*k]
for p in 0:0
    t0=300.0*p
    for t in 1:20; push!(ts,t0+t); push!(Is,50.0*k); end
    for t in 21:300; push!(ts,t0+t); push!(Is,21.43*k); end
end
cyc = CyclingProtocol(Dict("Protocol"=>"InputCurrentSeries","Times"=>ts,"Currents"=>Is,
    "LowerVoltageLimit"=>2.5,"UpperVoltageLimit"=>4.2,"InitialStateOfCharge"=>1.0,"InitialTemperature"=>298.15,"AmbientTemperature"=>298.15))
t0=time()
sim = Simulation(LithiumIonBattery(; model_settings=ms), cp_, cyc; simulation_settings=ss)
out = solve(sim; accept_invalid=true, info_level=-1)
T = out.states["ThermalModel"]["Temperature"]
t = out.time_series["Time"]
Tmax = vec(maximum(T, dims=2)); Tmin = vec(minimum(T, dims=2)); Tmean = vec(mean(T, dims=2))
println("secs=", round(time()-t0), " n=", length(t), " size(T)=", size(T))
println("Tmax_end=", Tmax[end]-273.15, " Tmin_end=", Tmin[end]-273.15, " max dT=", maximum(Tmax .- Tmin))
open("battmo_p4d_h$(ENV["HTC"]).json","w") do f; JSON.print(f, Dict("t"=>t,"Tmax"=>Tmax,"Tmin"=>Tmin,"Tmean"=>Tmean,"V"=>out.time_series["Voltage"],"I"=>out.time_series["Current"],"htc"=>cp_["Cell"]["SurfaceHeatTransferCoefficient"],"k"=>k)); end
