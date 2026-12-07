using BattMo, Jutul, JSON
cp_ = load_cell_parameters(; from_default_set = "chen_2020")
ms = load_model_settings(; from_default_set = "p2d")
ss = load_simulation_settings(; from_default_set = "p2d")
function mission(k; periods=3, burst=50.0, base=21.43)
    ts=Float64[0.0]; Is=Float64[burst*k]
    for p in 0:periods-1
        t0=300.0*p
        for t in 1:20; push!(ts,t0+t); push!(Is,burst*k); end
        for t in 21:300; push!(ts,t0+t); push!(Is,base*k); end
    end
    ts,Is
end
res=Dict()
for k in (1.0, 0.5, 0.3, 0.2)
  try
    ts,Is = mission(k)
    cyc = CyclingProtocol(Dict("Protocol"=>"InputCurrentSeries","Times"=>ts,"Currents"=>Is,
        "LowerVoltageLimit"=>2.5,"UpperVoltageLimit"=>4.2,"InitialStateOfCharge"=>1.0,"InitialTemperature"=>298.15,"AmbientTemperature"=>298.15))
    sim = Simulation(LithiumIonBattery(; model_settings=ms), cp_, cyc; simulation_settings=ss)
    out = solve(sim; accept_invalid=true, info_level=-1)
    t=out.time_series["Time"]; E=out.time_series["Voltage"]; I=out.time_series["Current"]
    # time until current first drops below the request (voltage limit took over)
    req = [ (tt % 300) < 20 ? 50.0*k : 21.43*k for tt in t ]
    lim = findfirst(i -> I[i] < 0.98*req[i] && t[i] > 2, eachindex(t))
    res[string(k)] = Dict("t"=>t,"V"=>E,"I"=>I,"t_limit"=> lim===nothing ? nothing : t[lim], "Vmin"=>minimum(E))
    println(k, " Vmin=", round(minimum(E),digits=3), " t_limit=", lim===nothing ? "none" : t[lim], " tend=", t[end])
  catch e
    println(k, " FAILED: ", sprint(showerror, e)[1:min(120,end)]); res[string(k)]=Dict("failed"=>true)
  end
end
open("battmo_p2d.json","w") do f; JSON.print(f,res); end
